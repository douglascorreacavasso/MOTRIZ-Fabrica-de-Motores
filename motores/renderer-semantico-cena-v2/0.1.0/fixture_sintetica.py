"""Synthetic ROI fixture. No image, geometry or metadata copied from Douglas's files."""
import hashlib,copy,json
import numpy as np
import cv2

from pathlib import Path
from PIL import Image
ROOT=Path(__file__).parent
def fixture():
    img=np.zeros((384,384,3),np.uint8);img[:]=[65,21,18]
    # Arbitrary test geometry, explicitly not user's scene.
    rod1=[[18,195],[355,31]]
    rod2=[[22,205],[350,356]]
    for a,b in (rod1,rod2): cv2.line(img,tuple(a),tuple(b),(82,82,100),14,cv2.LINE_AA)
    # exactly two points in each rod
    for a,b in (rod1,rod2):
        for t in (.28,.69):
            pos=tuple(np.rint(np.array(a)+(np.array(b)-a)*t).astype(int))
            cv2.circle(img,pos,5,(95,205,255),-1,cv2.LINE_AA)
    cv2.line(img,(147,147),(147,251),(255,207,66),9,cv2.LINE_AA)
    def pt(x):return [a/384 for a in x]
    raw={"schema_version":"1.0","requires_explicit_opt_in":True,"source":{"semantic_materials":"confirmado_usuario","geometry":"fixture_sintetica_nao_cliente"},"roi_sha256_rgb":hashlib.sha256(img.tobytes()).hexdigest(),"objects":[
        {"id":"lamp","primitive":"capsule","a":pt([147,147]),"b":pt([147,251]),"radius":4.5/384,"material":"metal_neon_orange","emission_rgb_linear":[1.05,.52,.10],"occlusion_order":0},
        {"id":"a","primitive":"cylinder","a":pt(rod1[0]),"b":pt(rod1[1]),"radius":7/384,"material":"cristal_plasma_azul","emission_rgb_linear":[.025,.32,.72],"phase":.3,"collars_axial":[],"occlusion_order":1},
        {"id":"b","primitive":"cylinder","a":pt(rod2[0]),"b":pt(rod2[1]),"radius":7/384,"material":"cristal_plasma_azul","emission_rgb_linear":[.025,.32,.72],"phase":1.2,"collars_axial":[],"occlusion_order":2}],
    "wall":{"material":"concreto_vermelho_indireto","seams_x":[.50,.84],"relief_segments":[[pt([20,150]),pt([35,165])]]},"intersections":[{"objects":["a","b"],"classification":"projected_overlap","depth_order":"b_front","origin":"synthetic"}]}
    return img,raw
