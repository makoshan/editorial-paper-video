"""生成一个独立的两秒示例：滑块沿导向槽落位，随后销钉插入。单位为米。"""
import argparse
import json
import struct
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=Path)
target = parser.parse_args().directory
target.mkdir(parents=True, exist_ok=True)
binary, views, accessors = bytearray(), [], []

def add(rows, kind, bounds=False):
    while len(binary) % 4:
        binary.append(0)
    raw = b"".join(struct.pack("<" + "f" * len(row), *row) for row in rows)
    views.append(dict(buffer=0, byteOffset=len(binary), byteLength=len(raw)))
    binary.extend(raw)
    item = dict(bufferView=len(views)-1, componentType=5126, count=len(rows), type=kind)
    if bounds:
        item.update(min=list(map(min,zip(*rows))), max=list(map(max,zip(*rows))))
    accessors.append(item)
    return len(accessors)-1

# 用同一单位立方体网格实例化底座、两根导轨和滑块。
corners = [(x,y,z) for x in (-.5,.5) for y in (-.5,.5) for z in (-.5,.5)]
faces = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(1,5,7,3),(0,2,6,4)]
xyz = [corners[face[i]] for face in faces for i in (0,1,2,0,2,3)]
pos = add(xyz,"VEC3",True)
materials = [dict(doubleSided=True,pbrMetallicRoughness=dict(baseColorFactor=c,metallicFactor=.1,roughnessFactor=.7))
             for c in ([.20,.26,.23,1],[.39,.57,.35,1],[.85,.51,.16,1])]
meshes = [dict(primitives=[dict(attributes=dict(POSITION=pos),material=i)]) for i in range(3)]
pieces = [
    ("底板",0,[0,0,0],[.09,.004,.12]),
    ("左导轨",0,[-.032,.008,0],[.008,.012,.12]),
    ("右导轨",0,[.032,.008,0],[.008,.012,.12]),
    ("滑块",1,[0,.008,.105],[.054,.012,.04]),
    ("挡销",2,[0,.06,.027],[.008,.008,.008])]
nodes = [dict(name=n,mesh=i,translation=p,scale=s) for n,i,p,s in pieces]
times = add([(x,) for x in (0,1,2)],"SCALAR",True)
paths = [[nodes[3]["translation"],[0,.008,0],[0,.008,0]],
         [nodes[4]["translation"],nodes[4]["translation"],[0,.006,.027]]]
samplers = [dict(input=times,output=add(seq,"VEC3"),interpolation="LINEAR") for seq in paths]
channels = [dict(sampler=i,target=dict(node=i+3,path="translation")) for i in range(2)]
doc = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))],
    nodes=nodes, meshes=meshes, materials=materials, animations=[dict(name="装配",samplers=samplers,channels=channels)],
    buffers=[dict(byteLength=len(binary))],bufferViews=views,accessors=accessors)
metadata = json.dumps(doc,ensure_ascii=False).encode()
metadata += b" " * (-len(metadata) % 4)
payload = struct.pack("<I4s",len(metadata),b"JSON")+metadata+struct.pack("<I4s",len(binary),b"BIN\0")+binary
(target/"demo.glb").write_bytes(struct.pack("<4sII",b"glTF",2,12+len(payload))+payload)
(target/"chapters.json").write_text('[[0,"滑块沿槽落位"],[1,"挡销落位"]]\n',encoding="utf-8")
