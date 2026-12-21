"""Optional local DINOv2 perception pack. No uploaded image leaves the computer.
Source: facebook/dinov2-small (Apache-2.0); ONNX conversion by onnx-community.
Install requirements-models.txt in an isolated environment. Model download is explicit.
"""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

MODEL = "onnx-community/dinov2-small-ONNX"
URL = "https://huggingface.co/onnx-community/dinov2-small-ONNX/resolve/main/onnx/model_quantized.onnx"
SHA256 = "7cfc69bd1874d20b9dbecdab057f21aeac7b90c2f560bd0fb66af86c78024f62"
DEFAULT = Path.home() / ".cain-autotelic" / "models" / "dinov2-small-int8.onnx"

def verify(path):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == SHA256

def install(path):
    if verify(path):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    try:
        with urllib.request.urlopen(URL, timeout=60) as response, tmp.open("wb") as out:
            size = 0
            while True:
                data = response.read(1024 * 1024)
                if not data:
                    break
                size += len(data)
                if size > 40 * 1024 * 1024:
                    raise ValueError("Unexpected model size")
                out.write(data)
        if not verify(tmp):
            raise ValueError("Model checksum mismatch")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

class Encoder:
    def __init__(self, model):
        import numpy as np
        import onnxruntime as ort
        if not verify(model):
            raise ValueError("Verified DINOv2 weights unavailable. Use --install first.")
        self.np = np
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(model), sess_options=opts, providers=["CPUExecutionProvider"])

    def encode(self, image):
        from PIL import Image
        import colorsys
        np = self.np
        im = image.convert("RGB")
        # Deliberately preserve the complete frame via resize; no semantic classifier.
        rgb = np.asarray(im.resize((224, 224), Image.Resampling.BICUBIC), dtype=np.float32) / 255
        pixels = ((rgb - np.array([.485,.456,.406],dtype=np.float32)) / np.array([.229,.224,.225],dtype=np.float32)).transpose(2,0,1)[None]
        outputs = self.session.run(None, {self.session.get_inputs()[0].name: pixels})
        hidden = next((a for a in outputs if a.ndim == 3 and a.shape[0] == 1 and a.shape[1] == 257), None)
        if hidden is None:
            raise ValueError("Expected DINOv2 patch-token output is missing")
        p = hidden[0,1:].reshape(16,16,-1)
        p = p / np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),1e-8)
        border = np.concatenate([p[0],p[-1],p[1:-1,0],p[1:-1,-1]],axis=0).mean(axis=0)
        border /= max(float(np.linalg.norm(border)),1e-8)
        sal = np.clip(1-np.sum(p*border,axis=-1),0,2).reshape(8,2,8,2).mean(axis=(1,3))
        sal /= max(float(sal.max()),1e-8)
        small = np.asarray(im.resize((8,8),Image.Resampling.BOX),dtype=np.float32)/255
        bg = np.concatenate([small[0],small[-1],small[1:-1,0],small[1:-1,-1]],axis=0).mean(axis=0)
        contrast = np.linalg.norm(small-bg,axis=-1)
        contrast /= max(float(contrast.max()),1e-8)
        mass = np.clip(.6*contrast+.4*sal,0,1)
        if float(mass.max()) <= 1e-8:
            raise ValueError("No usable visual variation")
        hues = []
        for r,g,b in small.reshape(-1,3):
            h,s,v=colorsys.rgb_to_hsv(float(r),float(g),float(b))
            hues.append(h*360 if s>.08 else -1)
        ref = {"mass":mass.reshape(-1).tolist(),"hues":hues}
        return {"schema":1,"reference":ref,"provenance":{"model":MODEL,"sha256":SHA256,"method":"DINOv2 patch contrast + RGB contrast, 8x8","license":"Apache-2.0 base weights"}}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",type=Path,default=DEFAULT)
    p.add_argument("--install",action="store_true")
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--image",type=Path)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    if args.install:
        install(args.model)
    if args.self_test or args.image:
        from PIL import Image, ImageDraw
        encoder=Encoder(args.model)
        if args.self_test:
            a=Image.new("RGB",(224,224),"white");ImageDraw.Draw(a).ellipse((10,50,100,140),fill="red")
            b=Image.new("RGB",(224,224),"white");ImageDraw.Draw(b).ellipse((124,50,214,140),fill="blue")
            x=encoder.encode(a);y=encoder.encode(b);np=encoder.np
            for v in [x,y]:
                assert len(v["reference"]["mass"])==64
                assert np.isfinite(v["reference"]["mass"]).all()
                assert max(v["reference"]["mass"])>0
            delta=float(np.mean(np.abs(np.array(x["reference"]["mass"])-np.array(y["reference"]["mass"]))))
            assert delta>.02
            report={"ok":True,"model":MODEL,"sha256":SHA256,"meanSpatialDifference":delta,"note":"two synthetic images; actual weight inference, not creative learning"}
            print(json.dumps(report))
            if args.output: args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
        if args.image:
            if not args.output: p.error("--image requires --output")
            if args.image.stat().st_size>20*1024*1024: raise ValueError("Image exceeds 20 MB")
            with Image.open(args.image) as im:
                if im.width*im.height>20_000_000: raise ValueError("Image exceeds pixel budget")
                result=encoder.encode(im)
            args.output.write_text(json.dumps(result,indent=2),encoding="utf-8")

if __name__=="__main__":
    main()
