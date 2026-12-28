"""DEMO - offline fixtures for verified Classic interior coordinates."""
import struct
import sys
from pathlib import Path

here=Path(__file__).resolve().parent
project=here.parent if here.name=='tests' else Path.home()/'Documents/Codex/2026-12-20/OblivionAtlas-LocalDev/.local/release-source'
sys.path.insert(0,str(project/'research/oate'))
if (here/'player_position.py').is_file():
    sys.path.insert(0,str(here))
    import player_position as live
else:
    from telemetry import player_position as live


class Demo:
    def __init__(self):
        self.cell=bytearray(0x54)
        self.cell[4]=0x30
        self.cell[0x24]=1
        struct.pack_into("<I",self.cell,12,0x033C7D)
        self.world=bytearray(16)
        self.world[4]=0x35
        struct.pack_into("<I",self.world,12,0x3c)
        self.rows={0x10000:self.cell,0x20000:self.world}

    def read(self,addr,n):
        return self.rows[addr][:n]


def test_demo_identity():
    mock=Demo()
    assert live._context(mock,live.IMAGE_BASE,0x10000)==("classic:oblivion.esm:033C7D",True,None)
    mock.cell[4]=0x31
    assert live._context(mock,live.IMAGE_BASE,0x10000)==(None,None,None)
    assert not live.as_dict(live.Position(0,0,0,1,1))["validation"]["context_valid"]


def test_demo_exterior():
    mock=Demo()
    struct.pack_into("<I",mock.cell,0x50,0x20000)
    assert live._context(mock,live.IMAGE_BASE,0x10000)==(None,None,None)
    mock.cell[0x24]=0
    for ref,name in [(60,'Cyrodiil'),(0x01C31B,'Cyrodiil'),(0x02C108,'Cyrodiil'),
                     (0x9f18,'Shivering Isles'),(0x11f7b,'The Fringe'),(123,None)]:
        struct.pack_into("<I",mock.world,12,ref)
        assert live._context(mock,live.IMAGE_BASE,0x10000)[2]==name


def test_demo_plugin_slot():
    mock=Demo()
    mock.rows.update({0x00B33A98:struct.pack('<I',0x30000),0x308D0:struct.pack('<I',5),
                      0x308E0:struct.pack('<I',0x40000),0x4001C:b'Knights.esp\0'})
    assert live._cell_key(mock,live.IMAGE_BASE,0x03012345)=='classic:knights.esp:012345'
    mock.rows[0x4001C]=b'DEMO.esp\0'
    assert live._cell_key(mock,live.IMAGE_BASE,0x03012345) is None
    assert live._cell_key(mock,live.IMAGE_BASE,0xff012345) is None
