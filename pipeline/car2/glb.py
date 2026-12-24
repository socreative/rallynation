"""Reads the downloaded model (a GLB file) with numpy only: triangles with their own corners, in the axes of the car (x to the right, y ahead, z up), and its pictures."""
import io, json, struct
import numpy as np
from PIL import Image

KIND = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; WIDE = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)


class Glb:
    def __init__(self, path):
        d = open(path, "rb").read(); n = struct.unpack("<I", d[12:16])[0]; self.g = json.loads(d[20:20 + n]); self.b = d[28 + n:]
    def array(self, i):
        g = self.g; a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; c = WIDE[a["type"]]; t = np.dtype(KIND[a["componentType"]]); o = v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride") or c * t.itemsize
        return np.ndarray((a["count"], c), t, self.b, o, (st, t.itemsize)).copy()
    def picture(self, texture):
        g = self.g; v = g["bufferViews"][g["images"][g["textures"][texture]["source"]]["bufferView"]]; o = v.get("byteOffset", 0); return Image.open(io.BytesIO(self.b[o:o + v["byteLength"]]))
    @staticmethod
    def matrix(o):
        if "matrix" in o: return np.array(o["matrix"], float).reshape(4, 4).T
        m = np.eye(4); x, y, z, w = o.get("rotation", (0, 0, 0, 1)); m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(o.get("scale", (1, 1, 1))); m[:3, 3] = o.get("translation", (0, 0, 0)); return m
    def pieces(self):
        """(name of the object, number of the material, places, normals, uv, triangles) of everything in the scene."""
        g, out = self.g, []; turn = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)      # the file: x to the left, y up, z ahead
        def walk(i, P):
            o = g["nodes"][i]; m = P @ self.matrix(o)
            if "mesh" in o:
                for p in g["meshes"][o["mesh"]]["primitives"]:
                    a = p["attributes"]; q = self.array(a["POSITION"]) @ m[:3, :3].T + m[:3, 3]; nn = self.array(a["NORMAL"]) @ np.linalg.inv(m[:3, :3]); t = self.array(p["indices"]).reshape(-1, 3).astype(np.int64)
                    if np.linalg.det(m[:3, :3]) < 0: t = t[:, ::-1]
                    out.append((o.get("name", ""), p["material"], q @ turn.T, nn @ turn.T / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-20), self.array(a["TEXCOORD_0"]).astype(float) if "TEXCOORD_0" in a else np.zeros((len(q), 2)), t))
            for c in o.get("children", []): walk(c, m)
        for i in g["scenes"][g.get("scene", 0)]["nodes"]: walk(i, np.eye(4))
        return out
