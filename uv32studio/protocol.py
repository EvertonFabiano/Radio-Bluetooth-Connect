"""Protocol reconstructed from recorded sessions; no memory-write command."""
import asyncio
import hashlib
import struct

BASE = '0000{}-0000-1000-8000-00805f9b34fb'
DATA = BASE.format('ffe1')
INIT = BASE.format('ff31')
SERVICE = BASE.format('ffe0')
# One observed initialization exchange. Not a device address or a password.
# Replaying this challenge on other firmware is experimental.
CHALLENGE = bytes.fromhex('3f3f3f3f0236104355055950385d20600e155104')
CHALLENGE_REPLY = bytes.fromhex('2121212121034b07084d00320257270f4402170c')
START = bytes.fromhex('53454e4421050d010101041108050d0d01110f091209100400')
RANGES = ((0x0000, 0x8040), (0x9000, 0x40), (0xA000, 0x2C0), (0xD000, 0x40))
TOTAL = sum(size for _, size in RANGES)

class ProtocolError(Exception):
    pass

def blocks():
    for start, size in RANGES:
        for offset in range(0, size, 128):
            yield start + offset, min(128, size - offset)

def read_request(address, size):
    if (address, size) not in BLOCKS and (address, size) != (0, 64):
        raise ProtocolError('Bloco fora do mapa conhecido')
    return struct.pack('>cHB', b'R', address, size)

BLOCKS = tuple(blocks())

def parse_block(packet, address, size):
    header = read_request(address, size)
    if len(packet) != 4 + size or packet[:4] != header:
        raise ProtocolError(f'Resposta inválida no endereço 0x{address:04X}')
    return packet[4:]

async def read_memory(exchange, progress=lambda done, total: None):
    result = bytearray()
    for index, (address, size) in enumerate(BLOCKS, 1):
        command = read_request(address, size)
        a = parse_block(await exchange(command, size + 4), address, size)
        b = parse_block(await exchange(command, size + 4), address, size)
        if a != b:
            raise ProtocolError(f'Leituras divergentes em 0x{address:04X}; backup cancelado')
        result.extend(a)
        progress(index, len(BLOCKS))
    if len(result) != TOTAL:
        raise ProtocolError('Tamanho de backup incorreto')
    return bytes(result)

class Session:
    def __init__(self, client):
        self.client = client
        self.queue = asyncio.Queue()

    def notification(self, _, data):
        self.queue.put_nowait(bytes(data))

    async def exchange(self, command, expected, uuid=DATA):
        # A session aborts on unexpected data instead of guessing frame boundaries.
        if not self.queue.empty():
            raise ProtocolError('Notificação inesperada antes do comando')
        for i in range(0, len(command), 20):
            await self.client.write_gatt_char(uuid, command[i:i+20], response=True)
        async def collect():
            reply = bytearray()
            while len(reply) < expected:
                reply.extend(await self.queue.get())
            if len(reply) != expected:
                raise ProtocolError('Comprimento inesperado da resposta')
            return bytes(reply)
        try:
            return await asyncio.wait_for(collect(), timeout=8)
        except asyncio.TimeoutError as exc:
            raise ProtocolError('Tempo de resposta excedido') from exc

    async def identify(self):
        await self.client.start_notify(DATA, self.notification)
        answer = await self.exchange(CHALLENGE, 20, INIT)
        if answer != CHALLENGE_REPLY:
            raise ProtocolError('Inicialização FF31 diferente do registro conhecido; operação cancelada')
        await asyncio.sleep(1.1)
        if await self.exchange(b'PROGRAMCOLORPROU', 1) != b'\x06':
            raise ProtocolError('Rádio não confirmou modo de programação')
        info = await self.exchange(b'F', 16)
        model = await self.exchange(b'M', 7)
        if model != b'UV32PRO':
            raise ProtocolError('Modelo incompatível: ' + repr(model))
        return model.decode('ascii'), info.hex(' ')

    async def backup(self, progress):
        if await self.exchange(START, 1) != b'\x06':
            raise ProtocolError('Rádio não confirmou leitura')
        return await read_memory(self.exchange, progress)


def digest(data):
    return hashlib.sha256(data).hexdigest()
