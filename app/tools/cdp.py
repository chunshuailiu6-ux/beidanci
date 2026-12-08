# -*- coding: utf-8 -*-
"""极简 Chrome DevTools Protocol 客户端（纯标准库 WebSocket）"""
import base64
import json
import os
import socket
import struct
import urllib.request


class WS:
    def __init__(self, url, timeout=20):
        assert url.startswith('ws://')
        rest = url[5:]
        if '/' in rest:
            hostport, path = rest.split('/', 1)
            path = '/' + path
        else:
            hostport, path = rest, '/'
        host, _, port = hostport.partition(':')
        self.sock = socket.create_connection((host, int(port or 80)), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            'GET %s HTTP/1.1\r\n'
            'Host: %s\r\n'
            'Upgrade: websocket\r\n'
            'Connection: Upgrade\r\n'
            'Sec-WebSocket-Key: %s\r\n'
            'Sec-WebSocket-Version: 13\r\n\r\n'
        ) % (path, hostport, key)
        self.sock.sendall(req.encode())
        buf = b''
        while b'\r\n\r\n' not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError('handshake closed')
            buf += chunk
        head, self.buf = buf.split(b'\r\n\r\n', 1)
        if b'101' not in head.split(b'\r\n')[0]:
            raise RuntimeError('handshake failed: ' + head.decode('latin1'))
        self._id = 0

    # --- 帧 ---
    def _read_exact(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise RuntimeError('socket closed')
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, obj):
        data = json.dumps(obj).encode()
        header = bytearray([0x81])
        n = len(data)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header += struct.pack('>H', n)
        else:
            header.append(0x80 | 127)
            header += struct.pack('>Q', n)
        mask = os.urandom(4)
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.sock.sendall(bytes(header) + masked)

    def recv_message(self):
        frames = []
        while True:
            b1, b2 = self._read_exact(2)
            fin = b1 & 0x80
            opcode = b1 & 0x0F
            masked = b2 & 0x80
            ln = b2 & 0x7F
            if ln == 126:
                ln = struct.unpack('>H', self._read_exact(2))[0]
            elif ln == 127:
                ln = struct.unpack('>Q', self._read_exact(8))[0]
            mask = self._read_exact(4) if masked else None
            payload = self._read_exact(ln)
            if mask:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            if opcode == 0x8:
                raise RuntimeError('websocket closed by peer')
            if opcode == 0x9:  # ping
                self._pong(payload)
                continue
            if opcode == 0xA:
                continue
            frames.append(payload)
            if fin:
                return b''.join(frames).decode('utf-8', 'replace')

    def _pong(self, payload):
        header = bytearray([0x8A])
        n = len(payload)
        header.append(0x80 | n)
        mask = os.urandom(4)
        header += mask
        self.sock.sendall(bytes(header) + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def call(self, method, params=None, timeout=25):
        self._id += 1
        mid = self._id
        self.send({'id': mid, 'method': method, 'params': params or {}})
        deadline = timeout * 4
        for _ in range(deadline):
            msg = json.loads(self.recv_message())
            if msg.get('id') == mid:
                if 'error' in msg:
                    raise RuntimeError(str(msg['error']))
                return msg.get('result', {})
        raise TimeoutError(method)

    def evaluate(self, expr, timeout=25):
        r = self.call('Runtime.evaluate', {
            'expression': expr,
            'returnByValue': True,
            'awaitPromise': True,
            'userGesture': True,
        }, timeout=timeout)
        if r.get('exceptionDetails'):
            raise RuntimeError(json.dumps(r['exceptionDetails'], ensure_ascii=False)[:400])
        return r.get('result', {}).get('value')

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def targets(port=9222, host='127.0.0.1'):
    with urllib.request.urlopen('http://%s:%d/json' % (host, port), timeout=10) as r:
        return json.loads(r.read().decode())


def first_page(port=9222, host='127.0.0.1'):
    for t in targets(port, host):
        if t.get('type') == 'page' and t.get('webSocketDebuggerUrl'):
            return t
    raise RuntimeError('no debug target: ' + json.dumps(targets(port, host))[:300])
