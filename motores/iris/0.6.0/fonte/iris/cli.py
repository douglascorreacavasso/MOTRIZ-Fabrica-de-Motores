import argparse
from .io import load_image,export
from .core import automatic,grabcut
from .sam import SAM2

def main():
    p=argparse.ArgumentParser(description='ÍRIS — segmentação local'); p.add_argument('image'); p.add_argument('output'); p.add_argument('--box',nargs=4,type=int); p.add_argument('--checkpoint'); p.add_argument('--variant',default='small',choices=['tiny','small','base_plus','large']); p.add_argument('--device',default='cpu',choices=['cpu','cuda']); a=p.parse_args()
    im=load_image(a.image)
    if a.checkpoint:
        model=SAM2(a.checkpoint,a.variant,a.device); regions=[model.segment(im,a.box)] if a.box else model.automatic(im)
    else: regions=[grabcut(im,a.box)] if a.box else automatic(im)
    print(export(im,regions,a.output))
if __name__=='__main__': main()
