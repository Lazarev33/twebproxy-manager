#!/usr/bin/env python3
"""Disposable Entry fixture. Close a TCP connection before the SSH banner."""
import asyncio
from pathlib import Path

assert Path('/etc/twebproxy-disposable-lab').read_bytes() == Path('/etc/machine-id').read_bytes()
flag = Path('/run/twp-rc3-management-gate')


async def copy(source, destination):
    try:
        while data := await source.read(65536):
            destination.write(data)
            await destination.drain()
        destination.write_eof()
    except (OSError, RuntimeError):
        pass


async def connect(reader, writer):
    try:
        mode = flag.read_text().strip() if flag.exists() else 'pass'
        if mode in ('once', 'closed'):
            # Silent TCP reachability checks run after the management RPC.
            if mode == 'once':
                flag.unlink()
            return
        source, target = await asyncio.open_connection('192.0.2.21', 22, local_addr=('192.0.2.20', 0))
        try:
            await asyncio.gather(copy(reader, target), copy(source, writer))
        finally:
            target.close()
    finally:
        writer.close()


async def main():
    async with await asyncio.start_server(connect, '192.0.2.20', 2222) as server:
        await server.serve_forever()


asyncio.run(main())
