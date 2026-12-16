import unittest
from uv32studio.protocol import *

class ProtocolTests(unittest.IsolatedAsyncioTestCase):
    def test_layout(self):
        self.assertEqual(len(BLOCKS),265)
        self.assertEqual(sum(n for a,n in BLOCKS),33664)
        self.assertEqual(BLOCKS[-1],(0xd000,64))
    def test_header(self):
        self.assertEqual(read_request(0,128),b'R\x00\x00\x80')
        with self.assertRaises(ProtocolError):read_request(3,128)
    def test_invalid_reply(self):
        with self.assertRaises(ProtocolError):parse_block(b'W\0\0\x80'+bytes(128),0,128)
        with self.assertRaises(ProtocolError):parse_block(b'R\0\0\x80'+bytes(127),0,128)
    async def test_backup(self):
        async def exchange(command,n):return command+bytes([17])*(n-4)
        done=[]
        data=await read_memory(exchange,lambda a,b:done.append((a,b)))
        self.assertEqual(data,bytes([17])*TOTAL);self.assertEqual(done[-1],(265,265))
    async def test_mismatch(self):
        count=0
        async def exchange(command,n):
            nonlocal count
            count+=1;return command+bytes([count])*(n-4)
        with self.assertRaises(ProtocolError):await read_memory(exchange)
    async def test_handshake_and_fragments(self):
        class Mock:
            async def start_notify(self,uuid,cb):self.cb=cb
            async def write_gatt_char(self,uuid,data,response):
                replies={CHALLENGE:CHALLENGE_REPLY,b'PROGRAMCOLORPROU':b'\x06',b'F':bytes(16),b'M':b'UV32PRO',START[:20]:b'\x06'}
                if data in replies:
                    r=replies[data];self.cb(None,r[:3]);
                    if len(r)>3:self.cb(None,r[3:])
                elif data==START[20:]:pass
                else:raise AssertionError(data)
        s=Session(Mock());model,info=await s.identify();self.assertEqual(model,'UV32PRO');self.assertEqual(await s.exchange(START,1),b'\x06')
