"""Builds the two small text-reading models in public/ocr/ (needed only to update them).

They are the PP-OCRv6 "small" models shipped inside the free `rapidocr` package (Apache 2.0), made
lighter for a phone: only the letters used in Italy are kept and the weights are stored in half precision.
    pip install rapidocr onnxruntime onnx && python scripts/build-ocr-models.py
Letters go to letters.json: position 0 is "nothing", then one entry per output of the model.
"""
import glob
import json
import os

import numpy as np
import onnx
import rapidocr
from onnx import TensorProto, helper, numpy_helper as nh

SRC = os.path.join(os.path.dirname(rapidocr.__file__), "models")
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "ocr")
KEEP = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
           "ÀÁÂÄÇÈÉÊËÌÍÎÏÑÒÓÔÖÙÚÛÜàáâäçèéêëìíîïñòóôöùúûüß"
           " !\"#$%&'()*+,-./:;<=>?@[]_|~°·•€£«»“”‘’–—…№×★")


def half(model):
    g = model.graph
    casts = []
    for init in list(g.initializer):
        a = nh.to_array(init)
        if a.dtype != np.float32 or a.size < 256:
            continue
        g.initializer.remove(init)
        g.initializer.append(nh.from_array(np.clip(a, -65504, 65504).astype(np.float16), init.name + "_h"))
        casts.append(helper.make_node("Cast", [init.name + "_h"], [init.name], to=TensorProto.FLOAT))
    nodes = casts + list(g.node)
    del g.node[:]
    g.node.extend(nodes)
    # weights must not be listed as inputs
    names = {i.name for i in g.initializer} | {c.output[0] for c in casts}
    keep = [i for i in g.input if i.name not in names]
    del g.input[:]
    g.input.extend(keep)
    return model


def main():
    det = onnx.load(glob.glob(f"{SRC}/PP-OCRv6_det_small.onnx")[0])
    onnx.save(half(det), f"{OUT}/find.onnx")

    rec = onnx.load(glob.glob(f"{SRC}/PP-OCRv6_rec_small.onnx")[0])
    chars = next(p.value for p in rec.metadata_props if p.key == "character").splitlines()
    letters = [""] + chars + [" "]
    g = rec.graph
    w = next(i for i in g.initializer if i.name == "linear_8.w_0")
    b = next(i for i in g.initializer if i.name == "linear_8.b_0")
    wa, ba = nh.to_array(w), nh.to_array(b)
    assert wa.shape[1] == len(letters), (wa.shape, len(letters))
    idx = [0] + [i for i, c in enumerate(letters) if i and c in KEEP]
    w.CopyFrom(nh.from_array(wa[:, idx], w.name))
    b.CopyFrom(nh.from_array(ba[..., idx], b.name))
    g.output[0].type.tensor_type.shape.dim[2].dim_value = len(idx)
    del g.value_info[:]
    del rec.metadata_props[:]
    onnx.save(half(rec), f"{OUT}/read.onnx")
    with open(f"{OUT}/letters.json", "w", encoding="utf-8") as f:
        json.dump([letters[i] for i in idx], f, ensure_ascii=False)
    print(len(idx), "letters; missing:", KEEP - set(letters))


main()
