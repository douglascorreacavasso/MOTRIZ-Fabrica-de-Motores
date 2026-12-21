"""Optional official SAM 2.1 adapter. No automatic download, no silent fallback."""
from pathlib import Path
from .core import Region,rgb,box_checked
import numpy as np
class SAM2:
    def __init__(self, checkpoint, variant='small', device='cpu'):
        configs={'tiny':'t','small':'s','base_plus':'b+','large':'l'}
        if variant not in configs: raise ValueError('Variante desconhecida')
        if not Path(checkpoint).is_file(): raise FileNotFoundError('Checkpoint local não encontrado')
        import torch
        if device=='cuda' and not torch.cuda.is_available(): raise RuntimeError('CUDA indisponível')
        from sam2.build_sam import build_sam2,build_sam2_video_predictor
        from sam2.sam2_image_predictor import SAM2ImagePredictor
        self.torch=torch; self.config=f'configs/sam2.1/sam2.1_hiera_{configs[variant]}.yaml'; self.checkpoint=str(Path(checkpoint).resolve()); self.device=device
        self.model=build_sam2(self.config,self.checkpoint,device=device); self.predictor=SAM2ImagePredictor(self.model); self.video_builder=build_sam2_video_predictor
    def segment(self,image,box=None,positive=(),negative=()):
        a=rgb(image); pts=list(positive)+list(negative); labels=[1]*len(positive)+[0]*len(negative)
        if box is None and not pts: raise ValueError('Forneça uma caixa ou pontos')
        if any(not (0<=x<a.shape[1] and 0<=y<a.shape[0]) for x,y in pts): raise ValueError('Ponto fora da imagem')
        with self.torch.inference_mode():
            self.predictor.set_image(a)
            masks,scores,_=self.predictor.predict(point_coords=np.array(pts,np.float32) if pts else None,point_labels=np.array(labels,np.int32) if pts else None,box=np.array(box_checked(a,box),np.float32) if box is not None else None,multimask_output=True)
        i=int(np.argmax(scores)); return Region(masks[i],'sam2.1',float(scores[i]))
    def automatic(self,image):
        from sam2.automatic_mask_generator import SAM2AutomaticMaskGenerator
        with self.torch.inference_mode():
            masks=SAM2AutomaticMaskGenerator(self.model).generate(rgb(image))
        return [Region(x['segmentation'],'sam2.1-auto',float(x['predicted_iou']),i+1) for i,x in enumerate(masks)]
    def track(self,video_path,box,frame_index=0,object_id=1):
        with self.torch.inference_mode():
            p=self.video_builder(self.config,self.checkpoint,device=self.device)
            state=p.init_state(video_path=str(video_path),offload_video_to_cpu=True,offload_state_to_cpu=True)
            p.add_new_points_or_box(state,frame_idx=frame_index,obj_id=object_id,box=np.array(box,np.float32))
            for frame,ids,logits in p.propagate_in_video(state):
                yield frame,[Region((logits[i]>0).detach().cpu().numpy().squeeze(0),'sam2.1-video',object_id=int(oid)) for i,oid in enumerate(ids)]
