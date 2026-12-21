'use strict';
(function(G){
const materialCatalog=[{"id":"marble","name":"Mármore","family":"natural","color":"#d9d4ca","rough":0.24,"metal":0,"origin":"PLAYER procedural R40","measured":false},{"id":"granite","name":"Granito","family":"natural","color":"#827b73","rough":0.72,"metal":0,"origin":"PLAYER procedural R40","measured":false},{"id":"slate","name":"Ardósia","family":"natural","color":"#464e56","rough":0.75,"metal":0,"origin":"PLAYER procedural R40","measured":false},{"id":"bark","name":"Casca de árvore","family":"natural","color":"#74503a","rough":0.9,"metal":0,"origin":"PLAYER procedural R40","measured":false},{"id":"cork","name":"Cortiça","family":"natural","color":"#b38a57","rough":0.89,"metal":0,"origin":"PLAYER procedural R40","measured":false},{"id":"leather","name":"Couro","family":"orgânico","color":"#784527","rough":0.58,"metal":0,"origin":"PLAYER procedural R40","measured":false},{"id":"denim","name":"Jeans","family":"têxtil","color":"#385479","rough":0.92,"metal":0,"origin":"PLAYER procedural R40","measured":false},{"id":"rubber","name":"Borracha","family":"industrial","color":"#33363a","rough":0.77,"metal":0,"origin":"PLAYER procedural R40","measured":false},{"id":"copper","name":"Cobre","family":"metal","color":"#c17b51","rough":0.3,"metal":1,"origin":"PLAYER procedural R40","measured":false},{"id":"brass","name":"Latão","family":"metal","color":"#bca05e","rough":0.28,"metal":1,"origin":"PLAYER procedural R40","measured":false},{"id":"rusted_steel","name":"Aço oxidado","family":"metal","color":"#74777a","rough":0.52,"metal":1,"origin":"PLAYER procedural R40","measured":false},{"id":"brushed_aluminum","name":"Alumínio escovado","family":"metal","color":"#a9b2bd","rough":0.29,"metal":1,"origin":"PLAYER procedural R40","measured":false},{"id":"porcelain","name":"Porcelana","family":"industrial","color":"#e4dfd4","rough":0.18,"metal":0,"origin":"PLAYER procedural R40","measured":false},{"id":"carbon_fiber","name":"Fibra de carbono","family":"industrial","color":"#41464c","rough":0.36,"metal":0,"origin":"PLAYER procedural R40","measured":false}];
const legacyKinds=['stone','brick','wood','metal','concrete','tile','fabric'],kinds=legacyKinds,allKinds=[...legacyKinds,...materialCatalog.map(m=>m.id)], levels=[0,256,512,1024,1024,2048,2048,4096,4096,8192];
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), mix=(a,b,t)=>a+(b-a)*t, mod=(x,n)=>(x%n+n)%n, smooth=t=>t*t*(3-2*t);

const brushes={paint:1,raise:4,crack:4,rust:6,wet:6,dust:6,moss:7};
function normalizeBrush(o){if(!o||!Object.prototype.hasOwnProperty.call(brushes,o.kind)||![o.u,o.v,o.radius,o.strength,o.hardness].every(Number.isFinite))return null;
return {kind:o.kind,u:clamp(o.u),v:clamp(o.v),radius:clamp(o.radius,.01,.35),strength:clamp(o.strength),hardness:clamp(o.hardness),color:typeof o.color==='string'&&/^#[0-9a-f]{6}$/i.test(o.color)?o.color:'#ffffff'};}
function strokes(o){return Array.isArray(o)?o.slice(0,128).map(normalizeBrush).filter(Boolean):[];}
function stamp(p,o){const b=normalizeBrush(o);if(!b||p.level<brushes[b.kind])throw Error('Pincel indisponível ou inválido');if((p.strokes||[]).length>=128)throw Error('Limite de 128 marcas por receita');return normalize({...p,strokes:[...(p.strokes||[]),b]});}
function strokePath(p,points,settings){
 const base=normalize(p);if(!Array.isArray(points)||!points.length||points.length>8192)throw Error('Traçado inválido');
 const brush=normalizeBrush({...settings,u:0,v:0});if(!brush||base.level<brushes[brush.kind])throw Error('Pincel indisponível ou inválido');
 if(points.some(q=>!Array.isArray(q)||q.length!==2||!q.every(Number.isFinite)))throw Error('Ponto inválido');
 const path=points.map(q=>q.map(x=>clamp(x))),marks=[];const step=Math.max(.005,brush.radius*.45),room=128-base.strokes.length;
 if(room<=0)throw Error('Limite de 128 marcas por receita');
 function mark(q){if(marks.length>=room)return false;marks.push({...brush,u:q[0],v:q[1]});return true;}
 mark(path[0]);let carry=0,limited=false;
 outer:for(let i=1;i<path.length;i++){const a=path[i-1],b=path[i],dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy);if(!len)continue;
 let d=step-carry;for(;d<=len+1e-10;d+=step){if(!mark([a[0]+dx*Math.min(1,d/len),a[1]+dy*Math.min(1,d/len)])){limited=true;break outer;}}carry=Math.max(0,len-(d-step));}
 const end=path[path.length-1],last=marks[marks.length-1];if(!limited&&Math.hypot(end[0]-last.u,end[1]-last.v)>step*.5&&!mark(end))limited=true;
 return {recipe:normalize({...base,strokes:[...base.strokes,...marks]}),added:marks.length,limited};
}

function applyBrushes(p,u,v,s){if(!p.strokes?.length)return s;
for(const b of p.strokes){if(p.level<brushes[b.kind])continue;let dx=Math.abs(u-b.u),dy=Math.abs(v-b.v);dx=Math.min(dx,1-dx);dy=Math.min(dy,1-dy);const d=Math.hypot(dx,dy)/b.radius;if(d>=1)continue;const a=b.strength*(b.hardness>=.999?1:1-smooth(clamp((d-b.hardness)/(1-b.hardness))));
const tint=(c,t=a)=>{s.color=s.color.map((x,i)=>mix(x,c[i],t));};
switch(b.kind){
case 'paint':tint([1,3,5].map(i=>parseInt(b.color.slice(i,i+2),16)/255));break;
case 'raise':s.height=clamp(s.height+a*.25);break;
case 'crack':{const w=a*clamp(1-dx/(b.radius*.16));s.height=clamp(s.height-w*.35);tint([.08,.07,.06],w*.7);break;}
case 'rust':tint([.49,.19,.06]);s.metal=mix(s.metal,0,a);s.rough=mix(s.rough,.9,a);s.height=clamp(s.height+a*.06);break;
case 'wet':s.color=s.color.map(x=>x*(1-.35*a));s.rough=mix(s.rough,.12,a);break;
case 'dust':tint([.67,.61,.51]);s.rough=mix(s.rough,.94,a);s.metal=mix(s.metal,0,a);break;
case 'moss':tint([.15,.32,.08]);s.height=clamp(s.height+a*.12);s.rough=mix(s.rough,.87,a);s.metal=mix(s.metal,0,a);s.mask=Math.max(s.mask,a);break;
} }
s.ao=clamp(.55+.45*s.height);return s;}

function validReference(r){return r?.version===1&&[4,8,16,32].every(n=>typeof r.pyramid?.[n]==='string'&&r.pyramid[n].length===n*n*6&&/^[0-9a-f]+$/i.test(r.pyramid[n]));}
const voxelCatalog=[{"id":"stone","name":"Pedra","kind":"stone","query":"rock surface seamless closeup","candidate":"https://polyhaven.com/a/rock_01","rough":0.83,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_stone.png","blob":"6676c15075ec0a0e58d8c45f2e7ec73a3662a491","license":"CC0-1.0","png":"iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAACXBIWXMAAAsTAAALEwEAmpwYAAAAgVBMVEWJpKaJpaeHoaOGoKKBmpyCm52Fn6GEnqCDnZ+DnJ6AmZuBmZuEnZ+KpKaBm52Kp6mCmpyIpKaFoKKHoKKEn6GEnJ6NqKqOrK6Mp6mOqqyLqKqNqauLpqiMqauKpqiLp6mNqqyOq62MqKqFnqCCnJ6GoaOJo6WIoqSHoqSKpaeIo6VTLgxCAAACQ0lEQVR42o3V23arIBAG4B+YQRJt9/nUNibRqMj7P+AWMKELTNPvKnExCxhmAB9xTIFFZv4rsMU+U+Cy4YfzuUMwNnhvoGAPL+nOCxHGG7o4JHbHC+J8fh9wxKIiot2ERAi4SQ7IdHH8U5W2+MARniYqI2Z4yQiH1XihlcRNez6kECd1tYPC1UTBXhbbixR5MCI7pwHJwQe8IZLkgZE4Q6TKI1o58vBskbidzvPxmva7izMM+CyfdsY33DELZJTp1ZT+TTMS0fClUdiUclopNyISTO/3/3dGTlFwUYh8gE21c2rLDUUypXDv3p9Gikgp82ZEo1Uaq9dl/ClblKPIYEtXjIeiSGHTcb6zhdqlysS2VLkN18QxwGpDNCFwGsGEgrO9htek1WFi0rFUzYB7NHkVFu7rmmpz/QI5ISfJC/eHZaJ6B0z7GOgsqC+bl+l2bgNR44CBiRhQ9Iw19cfUKBANEbMew++qQjD4VpE1IU7d+sPElTVqQk4grAxsRgD/QsBDrq4h4M0n3+yPpYlF1+Gu9g34vLY7pdU+EnbnzcjNx99zqCLpnrCSsbS9F2S+rFdiRcRcKSx+MNuY8K0MiuXjIfR+5GD2a/GcsjWlNuzSK8hPkESx2l/+nE/dG6BNpQfctK0IZRf9DLd/fI3Ey4yF8F2vkVHp7oAyMowsb6qyU/fY4L/bOwEsULKDqkYsxkEbiauhZ6YeH6lqqjWS2RVNWHbwL2z73is7QpQdzCjcUkl1lk3Xa6WwjSnQ+CwuHm78B3K4LZ96iv41AAAAAElFTkSuQmCC"},{"id":"cobblestone","name":"Pedregulho","kind":"stone","query":"cobblestone pavement rock texture","candidate":"https://polyhaven.com/a/cobblestone_floor_001","rough":0.88,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_cobble.png","blob":"d555b889ae938e5bf961fe90414b23d9239cf72c","license":"CC0-1.0","png":"iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAACXBIWXMAAAsTAAALEwEAmpwYAAAA2FBMVEVfc3RgdHVkeHpne31lenxrgYNofoBnfX9ofX9nfH5me31pf4Fsg4VrgoRqgIJqgYNsgoRkeXtjd3lkeXpleXtpfoBjeHlnfH1jd3hfdHVjeHpme3xne35shIZgdXdmfH5keHljd3pthIZqf4FpgIJbbm9rgIJme35rg4VecnRbb29le31gc3Vcb3FjdnhkentdcXFid3lccXJidndec3RfcnNnfH9menxdcXNfc3Vfc3NhdXdhdndgdXZidnhgdHZid3habm9lenthdXZbb3BccHFdcXJecnOiud2+AAACt0lEQVR42n3W6XabMBAF4DFgoyu8J46zNUn3vc0eO45XJPT+b1SmYCFBm++nmMuAjpgDAWz0TI6HGKV2d2+AAgHsgP4Z6HWtnh8IDDnMPjD8bwBvW2SlEZqBYVwGXv5ajOQxFdYHyAnvkRivHLbWpAqZRJRS7lQid3oSIjfwAyJTmkrZBoiD1oLrZDDbKs2N+k6gAyw0VfQZgCkg5GqmtKFMXUgkb2z9hxiRJocxAFtrlREz6naE5IvzBktDrlkA4PKj0lVTtZFIeKfayEUZ1QDYZcbtqswZMPnUR+7RGPJlQR6or0XYW2VUl/ER8bUkSpeaGsxnjOuBc5SmLWrYAZt6AFb0QDUvwONdPSBgrZoN8JiSL30EEANMzslzB0C0yLfixV5v0O8AOCIP2JJ8x/YEvksgvduNwKbH5DJBdQB7wBVVFijt3C/p0D3hAlg/EO0KEoBIwFJbLoCka7UBKSXB4mt9zgTcZHUI1ulWYuRsINw/ax+YrlYSzc964gZEz7+TldTmBtn6Sgcur94G3ncdE7jaZb3wAh030IdLJIPekNt6gdgP1ImOfUwKi8DQCbRtnRPZo+3Szjj/9eToRI+xp7clyq4j5AZ+h+hmrrdaqwXAxIvOSkTmXvgzrg+EpDTPD1InYNEtOfQRAGFbJACkHSlqjuYIyyRyccKZ4QS5p6pAm+YIMykKot8G2NiQZc7FvSHf7Am+JVXWItBUY37E3sYLQ5UNMkN1agqwi7EAcyt+bzJq2IBd/VTfvkYAQjcQPrWINSboqVHXxmi9/C5w51yLETxTzRFvpNKmGPF8IG68yZQ2GwRKGSrp7T1wTIX5IYAz8gXAaUYVo0KII97RzYEE25ArbfxrmHNeGkchSvKEHBFfJdczHPFEeGN1/QuvBjq9N91BEqfzVoEkXgvYY5+EsvAHqgVwH1/g2gsAAAAASUVORK5CYII="},{"id":"bricks","name":"Tijolos","kind":"brick","query":"red brick wall seamless texture","candidate":"https://polyhaven.com/a/brick_wall_001","rough":0.78,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_brick.png","blob":"80d16d2fca9697d6056fca7cd53652926818ec3a","license":"CC0-1.0","png":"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"},{"id":"oak_planks","name":"Madeira","kind":"wood","query":"oak wood plank grain texture","candidate":"https://polyhaven.com/a/wood_planks","rough":0.65,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_wood.png","blob":"8745c5124a309fd6d0db3602cc87ce3064c9c88e","license":"CC0-1.0","png":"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"},{"id":"dirt","name":"Terra","kind":"concrete","query":"soil dirt macro texture","candidate":"https://polyhaven.com/a/park_dirt","rough":0.9,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_dirt.png","blob":"31dd98d9414afc8f9cd2e964a1d9d8b432e3e314","license":"CC0-1.0","png":"iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAACXBIWXMAAAsTAAALEwEAmpwYAAAA8FBMVEWaZz6baT2ZZj2XZT2RYDmRYjmYZzyUYjqYZTyVZTuQYTibaD+QXziTYTmMXDaSYzqBVTGAVTKDVzODVjGGWTSNXTeKXDaAVDCJWzWEVzKFWDOXZjuWZDyWZjyEWDSQYDqCVjKTZDuaaDyHWjWLWzWYZj6OXjiNXzeGWzSqckSmcUKaaT6lcEGkcEKlbkGbaj+qdESmb0KebECnckOpdEWocUSpckWoc0Sfaj+fbD+hbkGjb0GkbkKeakCrdUWrc0WncEOgbUCcaj6daz+hbEGga0CdaT+jbUGcaD6UZDqaZjySYTqXZDuVYzuZaD2bZz2azzhdAAACzUlEQVR42o3UZ3ubPBgF4KPB8IiDR5rud+/ZmW2c2EbYaPz/f1MJ1QRUmvT+4A+6ruPzIITwEBrxWhyul2IEb4S2lHsUHcWbj/m1X0t/RhvjtSE66N95nn8sYe2fTBdxu+E4iuxUkUEHya1LAGQyzbKFNGgYAxozhi59tcwvCUCeZM5sQPCIUhhYv2befId76yCtQetfK15k3vcVGjf56lwD3p4NdhUkDuQsc06PW91uPwQ8yR0kBgfp88ziBI13NvB+29lkRLiX/pRlY7QU/+TLaw2P+gBPcS/+/Td03a5woCvfwNBGENBoqDqAfgYaIZkoGeNAxgQtF5vNbdHuDcW2LXlFNTy9EUI0gf1kgJDkteolPBe4A7zJ6ewoLFHcY6gRYRF47ozNIzjBllkE8P4r3sLTT23gmUQH5V6CPifTZ4qg4xX3JProsUT/IwxpU8nQYhBwJzeJhrzScNJB0lwVe4VaDIRoulNwktZ0ccSVP6oJw9cMuLODtT9s9dFhBUWJEOOWHy91D1YB8bAO/kVKiHM45IaiEXFrTGG94DyhgKw4j4BCCIgtHLH81wCe+cEVDDQsoxRqrFJA6QK3pv7Y8/xdM1yayBghAx/Y1A3/28AHgscQG/CKM/exP47goHxzrdHPaMZ619HLsF3EI4pvdsSdPUJkvS0BJOOKkRGBpbF2BTvuKATuhBDr+sKfz55P6j/cfjhbN689MugyNrAFRq8zZzpnerXM8ysAJuJOjMBWXF4AbJbVFgTnNvBHCUCN+ZGSGipRiqFR3LnSZO4bTgjIyr7KOwBU7bVrqvoeZZj5gBt5syooGn60FwhMPgfgUHS4A5wGFy59ejqd2sDrEb70C5NKwyovxOoG3mhfnSxm2QnBA66X+VLgwJBRfCzxkE2e539q9Hq5k+mPMOh4awNnFH3MMbeG3ym0FVfidot+Ea8N8K2iLy/QT2r1Y6nKitd6AAAAAElFTkSuQmCC"},{"id":"grass_block","name":"Grama","kind":"concrete","query":"green grass ground overhead texture","candidate":"https://polyhaven.com/a/sparse_grass","rough":0.9,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_grass.png","blob":"21b52830656c14f168804cc9660f5e8abb281217","license":"CC0-1.0","png":"iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAACXBIWXMAAAsTAAALEwEAmpwYAAAA6lBMVEUdu2AdvGAdumAcuF4ctl0cul8btl0duV8ctVwbtV0bslsev2IevmIZqVUZqlYZqVYZq1YZrFcdt14arVgarFcZq1cZrVgbsloctV0arlgbs1wasFkdu2EZrFgbsFoasVobr1kZqlUbtF0bsVoctFwasFoarlkarVcar1kaq1ccuF0ewmMev2Mev2EevWIcu2AdvWAcumAdu18evWEctlwduWAbtlwdvmEewWMctl4fxGQewGIfwWMfwGMfwmMevmEfw2QfwmQdvWEduF4cuV4dvGEct10ct14btVwbtFsbtFwbs1scuV8dul9eHfLhAAAC4klEQVR42p3V53ajMBAF4CskG5cYO5uyvffea7IxNqZp0Pu/zmpAEAjkZHe/PxwbXY/kEQKXkWRlGLT9XfqMjpSICtQ8tIiz0NrA0lMfNUW3mmGFFkDU5OcceMtRTTM9QkVkX5rxlBuumaeobMLwFCyhvECjqK850Q7YEWUGpe9hGIPJfISegqwUMK0/4ceJW9sn9Bhi3wCMBWrxFpcyUmVEuYdLCDMYcrMXSHDO8/wkm7mlRtdY+hVt4gVeRi7JKyaGCi3YKuo0zhwhOPQAb6Jz7UORldT5u4E1A9vlO9fMFYLguNo5mQAmRFTOYbMFUjt+n+dn7NcuMAtsYHnTB6Yzn29p0mXrf50B8b3lgn8FRhEZMHMQYLl6wM0dKZTKGa3DMFwD/uq4aXUV8B8uUcQCLR7P4fO7vfmc0xG6Jren+Dcx/lc07XRe4irJTMvWp9zFhYdG/3nM6rsmJ4XSrYMyZuRYy36g6U5C1f8+PQr2YxQZWblBx0+uIF2JnAcAuL4KDmIgGzo/FFFTMyE25rU/fxYDI6LWXZik4ECCBulsOlWKy91RQJWA44Gny9dzQvQf6nF5SccZgbK/6Kn060oESofHh2L4+AAVgw1+Hc4xmEAOxq0xeJJL0ZyFGwGpRO+IRgqmiXT5wOUSbL03f2MDpAt0jVExmhLuhpX7aHdEuRavT9ExIlP1m1K0A67mehP+Qteo2lHaXNxhU1MFNmhs4Uj3860KqnDrPmkC8VkzO1OgQ33x0PjQjOdiPQX6mnfJJh54JRoMWiO0trgoo3G9jk7Fk5ArhHu44BVR+SryJGlX8T3Y9zOI+Y/2thHCpAV2USQ5ML5OEzBNCmi/fvw7YP7k6fHRftpeyw1Yu847m90I7kcGtFjyiY0Wk1RLstDmB/akBh4H1mzgiWMTtJjDRfn5ZhAs+i3QpCdKpR9xzrvttv5hcCDOvzUeLlPfKfYfubEy/aYpxZWk57Z7qX//DyEPjG4F86UYAAAAAElFTkSuQmCC"},{"id":"sand","name":"Areia","kind":"concrete","query":"fine dry sand surface texture","candidate":"https://polyhaven.com/a/park_sand","rough":0.88,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_sand.png","blob":"d81bc4733aa4952713dfe106d35e0523f2452c07","license":"CC0-1.0","png":"iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAACXBIWXMAAAsTAAALEwEAmpwYAAAA6lBMVEXs3Ljz4r7y4b3x4Lzw4Lzw37vv37vv3rru3rru3bnt3bnt3bjs3bnt3Ljs3Lns3Lfr3Ljs27js27fr27jr27fq2rfq2rbp2rbp2bbp2bXo2bXo2LXn2LXn2LTn17Xn17Tm17Tm17Pm1rPl1rPl1rLl1bPl1bLk1bLk1LLk1LHj1LLj1LHj07Hi07Hi07Di0rDh0rDh0q/g0rDh0a/g0a/g0a7f0a/f0a7g0K/f0K/f0K7e0K7ez67ez63dz63dzq3dzqzbzazbzavbzarbzKvazKray6rZy6rZy6nYy6nYyqnYyqjXyajWyKgeYMyeAAACTElEQVR42oXV6ULaQBQF4IPi0tDQJUMCpi0URJSYkJTjErRWu2FtfP/XKcuQmUmI/X7fk8nc2SD1+B99GMSEL4sFDEdUrpLglBszrvVgGjM3cizbTbl2lz1waWLB8J5K0AAE126yLJvfknRh6lL5YgEi5NLsKVv4Wpox7IBKKoRwI67cL+p/TBkJmERMTTjhjNLN/FF1SPFZ7ZJxC0Uj2cKFSxbFbaDij+bP2dNDqd6zsXRYL/UoWfbknqZQYMWq1XawQWkZuKNh/C6vzxPWcDO9X/M/2YyayIdk7SwCe1hxY+au9PpZH4CWqOstKkvGArrXey+twfWkL5tTNmXJReALVPDAgjj6LGByhbZkoC4ZdVs2CgTjQQcrTkBQ0xUwWPXNLBMsNUNqgXgIjVytumzjCJCnBJRGrgXTQW1hHxjEaeoBcANqgSMoaoD1EOLjmYDlJ1QBeaTKiV1IYkiqQPAGWx0cQvLDVAucO7LVFRrtkDmQYRNOErdRwfHOUypg4ACBujxNDa8fXlOHaUseuROUtPtxwgL4WBiSUROGt25/esky2cDOeQs6pxtwm/QY21i9mGXVC+ZGrPJJfXS/bmGtz0oTY6PtY0lErPYBG3ZN7ptWzGqRhdzuamPa3tb6uO13T0h2oLw6tAGoekNoAR31TFS9E8ppA/DJAYpC5m6p6Vm23eW0A1NzxI3Zb+NWDs8GvRFjoOqt/vmcZY8sOm7AFHHjTj6eJh+mHpW/i8A3FsAkLqjcP31n0QkM9pi6CxalHgxewpeFzrrwHypcCybdgm2LAAAAAElFTkSuQmCC"},{"id":"clay","name":"Argila","kind":"concrete","query":"natural clay surface macro","candidate":"https://ambientcg.com/view?id=Clay001","rough":0.8,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_clay.png","blob":"f842d77bb4e9b7ddad516d957828982d5b4a1a8b","license":"CC0-1.0","png":"iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAACXBIWXMAAAsTAAALEwEAmpwYAAAAPFBMVEWRrq+XsrOWsbKVsLGUr7CTrq+RrK2Qq6yPqquOqaqMqKqMp6iLpqeJpKWIo6SGo6SGoaKFoKGDoKGDnp9gDPUIAAABp0lEQVR42o2W0bKCMAxEV6QNtAkC/f9/vc4UWzJJ9Z43x01cNqEVF6v8YIWG5TsMDakvc5IP2+AHsjQSAqJcvMpeewRopJNvn7dSyrGJSIRmkUprxlV/ljevasg4agCI/HFUys76iW1GzLK1Zz4OcfQk3+BoCtLV7o2jJ4wcHaWc+0g/TyYjPmsk7oTD4zGZITgFuetbRUhycRxH2Xz7YXoXPAHUzDt3/VbH1SomFZGBMzTPrzPglTCAxZIJIwimN5tNi+gwtDotEQbhRG1LVcECTZg+T8nNP27d0enTrTGmj74XpBigmR91WIlFCEDMcisgdMw6LAkIxNILGA1rSc8XfcUs84wLYrlA1Ud4aHkF1Q8zjeX6iJB8nRqrr15ZFOB4vXLJVZtVA9UIbFCx9VZcAVKOUCxZXBI8gtt8PLBo5XY9w3MKvy8jVov29F/Bwf7XPRvbMdfKVAuIXSHRkvRKI8xQetOZ2IuIx+GTNwP2j0BZA7A4537q8kOdypzSmoTH99BeSjmssbGhVzEHv8rIDvj0CgCN3Hid+09HWTzGjui/f2f+AGRkQktVzLRDAAAAAElFTkSuQmCC"},{"id":"ice","name":"Gelo","kind":"tile","query":"blue translucent fractured ice macro texture","candidate":"https://ambientcg.com/view?id=Ice002","rough":0.15,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_ice.png","blob":"507446764515ba2a391afb8a447c5a220e1be3c9","license":"CC0-1.0","png":"iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAACXBIWXMAAAsTAAALEwEAmpwYAAAAclBMVEW46/y16vy06vyo5vy56/y26vy/7fy87Py26/zA7fy77Py66/y+7fzG7/zC7vy67PzF7/zB7fy97fzE7vzD7vzH7/y57Py36vyq5/y97Pyp5vyy6vyv6fyz6vyn5vyr6Pym5vys6Pyx6fyw6fyy6fy36/yPvRR7AAABj0lEQVR42rWVyZqCMBCEG4wdtrjNiiToNOb9X3EYJImAQHuYOniqiv9XadLgZW/NWD/XTpsteC35qfd/P/fTxH9hn0/VI49d54GdeY3HJOR4zq1/V86cT9N+6gQypQ4CWgkhhv5KJuN+zhFArtQHWgAo1MnzkGkanacoh/3UEbRCVXRHyzTz59vUaIOIW+14gh8gh4H+eOJPan8yqcc8U1lovIimPNM+wbl9P1O/eOyzDySyamZ53o977+8DEtNcz/GU7iYsNX1AfyGiGfIEHZXa+ftySHIfz/Yj8E06vw/QYj/C8biA76fT8vzDeH428bw/BALPNV6ZfxjxRGvfF/B4goDHEwQ8niDg8QQBi4eMqVyAxRNjWlIfYPFEiNIFWP0k7h/oArx+tHbvQxeojVjrh6zt+rwHzPp9UVnqts97YOH8oKq69wmBxwIw9hF4ntNRcPYLVM6WHgRj39Xgtc8Y+24T8fddJ858sucfjGa8D4EnSQvxEg8iZprP05AtkFg8XjfzT/0E8XmCnrznv3SxqMmsZC1OAAAAAElFTkSuQmCC"},{"id":"snow_block","name":"Neve","kind":"concrete","query":"fresh powder snow macro texture","candidate":"https://polyhaven.com/a/snow_02","rough":0.94,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_snow.png","blob":"3d5affce1139816a2996338ca20f98ad8c3fdc54","license":"CC0-1.0","png":"iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAACXBIWXMAAAsTAAALEwEAmpwYAAAAt1BMVEX////+///9///+/v/9/v/8/v/7/v/6/v/5/v/6/f/4/v/5/f/4/f/3/f/2/f/3/P/1/f/2/P/0/f/1/P/0/P/z/P/0+//y/P/z+//x/P/y+//x+//w+//v+//w+v/u+//v+v/t+//u+v/t+v/s+v/r+v/s+f/q+v/q+f/p+f/o+f/n+f/m+f/l+f/l+P/k+P/j+P/i+P/j9//i9//g9//f9//f9v/d9v/c9v/a9f/Z9f/Y9f/Y9P8bX2rqAAACXUlEQVR42oXV7XqaQBAF4FmjECvG0IHaRG0IH0X2TJukbdrE9P6vq6sC++wq6fsLHuYMCwxArRT/kZJDVXhfMybHpaAnuqrR+YYDSciV20DJcZx2u09/n7FXk+tC0Kti5gRHD7vd28sDgIBcHwXWPtBgT153xiOwJE8BS5Ik+bzFnn4yiWeN6oJc4wawtg0ER/r7nxfIdkKeKwwSQROQR23afo3WGr7mknyj9hJXzGkucMi2rZ9EijqJYE9SZr6Hq5y0TWNe9AmNo4Q5dkdE37VFio0FHd0Ijta3KTewpJr3q14w84wOAlvjXrOkinpqwREdrXCWzt27r7r6CGdIfTOlARo+kSIa0YCQ4GnqVJFroqijtk5A9OY6IJ/KvsTTdvMOhJ4gGbnNxxEZs9zop9oG9OpkKcz7RGLqEzJUCRuQTUiekI0pqTgrimCfLwAbmCvyKTaiwyP4pIjmGn3AjrxjzNyP9mgF2EAxprOCvs9VKbCBQtHEifhmJXoElEQqywIaoMJSYBGqC1K3eZ4znROmTjlAekYU5UZCJ6bLWsNDKRmc52tyqWCpRXCi63XrTv/o+h6CU9L3VU49N+9+9X1BKRhwTZ1xELVhlWrBgFr1TZk5OK6+xCC5cgYtImNSYVhN1jyJZ0R02QhO6dU6KwGJyJocXtywwTlNzLzSqEfkGdc466sJrIEl+QpBSz9oWHkcxxl0RJ417I9n9wirKYusQkOeue7qf7/tdi/wnUxbhc4PEzCncMkHciWCjn41gZ9waXKNAOvp9Rc8siFX5h7W8EhIjlDjfWU7d/8AQM/WWqtXsEsAAAAASUVORK5CYII="},{"id":"lava","name":"Lava","kind":"stone","query":"molten lava glowing basalt crust texture","candidate":"https://ambientcg.com/view?id=Lava004","rough":0.7,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_lava_source.png","blob":"a513e81eced61ddde2c4d510b679e53d391a12f8","license":"CC0-1.0","png":"iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAACXBIWXMAAAsTAAALEwEAmpwYAAABQVBMVEXoahfnahfpahfnaRfkaBbeZRbdZRXhZxbdZBXoaRfnaBflaBfgZxbmaRbpaxfeZRXkaBfiaBbpbBfudRbvdxXudhbschbscRbrbxb/lxP+lBP/lRP/lhP/mBP9khP+khP9kRPyhBTbZhXjZxf7jxP4iBTndRT0ghThbhTzfhXxexXxeRb9kBPeahTdaBX1iBTbZRXmdRTygxP5jRP6jRTfahThbRX7kBP1iBPkchT6jBT+lRP+kxPXYRXvfxPnZxfufhTvgBPcZRblaRb6jhP8kRPjcBTufxTpeRTfZRXfahXeZhXkZxbcZxXeZhbbYxXiZhbdZhXoaxfaZRXZZBXjaBbfZhXYYRXYYhXjaBfZYhXdZRblaBbhZhbcZRXlaRffZhbjZxbgZhbiZxbaZBXcZBXYYxXZYxXaYxXbZBXmaRdR3jfjAAACoElEQVR42oXV55KbPACF4SOB65Yku2k2ZFO+3r/03nvv2e61DegI3f8FJIANSGOS5/d5QcPAABaW8QMdFsCcNqjp9eASsR10ZbXur60fKwuDwpRWoHzMeX8OTw1+7qOwrZZF3ik70LIKjg2C4MwqcoZUDx4CSGgFaorK2rfg9IkiTknSB/bpBEuo9E9vnLl0HBk50eRzCUMniD3UnDj54W4PObnS7gImdYOXaCREdjA3mCDnGc8TcHltuoEuVrJNnXYkbKarmGlHugzGsghSUkWwHaTMJQJGzwPMZIEPyzYLcR5nBaqLitYo1QYVaVqcSQ4kEDEPElE9Ec9DZXWqWUoP5IRFMMFCwk9ZpyPm0MIC0nQSOhRzEIBr1T+k2SCBS5h9rWh58ZpzsUGdFJNxqpRzjHMbj54++cScD8v4LS3Jq6w4PwyC4Q5J7lh7EdHRFTIi4wthEJ7dJBnvoWaSKNq+FN/yx6ePTw1+J5la+xbpiiWACRm//vXsOapdgYrRDY/wCDNbm9Qd1Pjx1g4X+FLe982BrO/Jf/5lM9XeQ52/w/83rl5hAz3ak6g7rBn/F4bBvU+kS6lkeQk2kZLPwiAI72/SoZKOJ+Bqkdy6MwwvOnud7kNiAWZuX792mTVKjw8vnMsOWPho7acCi5kYnNOcS1bQZEqwkI4nCQv7aGQ4D95ndVEaNJKHyiAWwOfmvUDOqDLQvhSRpuou3rdb0wiQuywD7o5ikomHRZYU2RYwuhZ89/w/KbIFdOgGviz/pMd7qCxvKTWGaLvBEcz0T/4yXK8VZvvd2IdHJ2iV+98GYXCjD0ek7ECvYMY7OgiCW+uwyS7tYCpRFn+H4c2jsAnaQfwBpd5fG3/0erBFdqA+o26tD4cc2cFI4PuWZm/zV2d1tOiX4xl6AAAAAElFTkSuQmCC"},{"id":"water","name":"Água","kind":"tile","query":"water ripples surface overhead texture","candidate":null,"rough":0.12,"source":"https://github.com/minetest-mods/voxelpack_by_kenney/blob/6440c631e46bb4daa532e0db63c67a63ede3b90f/default_water_source.png","blob":"ac88a91ea98bdee881e517c6a151efa2d0900255","license":"CC0-1.0","png":"iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAAACXBIWXMAAAsTAAALEwEAmpwYAAAAt1BMVEWm4fXD7//C7//B7//A7//A7v+/7v6+7v697v697f687f677f667P667P257P247P637P236/636/216/216/yz6v2z6vyy6v2y6vyx6v2w6vyx6fyw6fyv6fyv6Pyv6Puu6Puu6Pqu5/uu5/qt5/qt5vms5vqs5vms5vis5fmr5fmr5fiq5fiq5Piq5Pep5Pep4/ep4/ao4/eo4/ao4van4van4vWm4vam4vWn4fWl4fWl4PWl4PSqEXuSAAABsklEQVR42pXVb3fSMBgF8Nvq7Jz/Jrg57A2JI1qhIAUaHLDv/7nE0XOapmly/L2+N+c5eZpTNBaMWKDjoBgmDDo2jCjRpRkmT+iih2CrRldJjw9vBRu/4Jsop+3hdfpqzAsFh5Ek77MRLfmbNHnHF7KGY0VS3CRpRssoeZ8P5FGQvEvTZCTYyr+KS76C6zDl2TjLBPvkBj3L5sicfY8GfdYVuTT6jnOSo+yefXINj3r6coU3go5JCa8fpPiYpukdO4Q28Kr4T3Yzpk0VOwzw3NBEVwcMMKBjKssDBv2RTqFYmSMCNEHLco+gZ02rMC0QYWa0CkV9jOU1rcIaEce1YFuQe0TsF2Rb0E+IWKncKujYNNsZybagnxG0neVsIXJ+vfjODggTSM/llA78HkyXwhrly+3tw6Xgt1/NaBPXSfJJkCzgc1oKdonzm/wsSGXgUSu6xPXV1YjkCh4lPYQQJGV76BMaRtHH/eKUrJq85DB1sn6J3wzONpIBFdAocs5xtgvmlfXYd4/72PzkAi7NoMpd108GSTjWDCvgUAzbxBbsQpeZ/OdEmhFbdGwFw2bN1v4CRvSYg5uHEfwAAAAASUVORK5CYII="}];
const referenceCatalog=[{"id":"ice","asset":"Ice002","provider":"ambientcg","technique":"procedural","width":256,"height":256,"license":"CC0-1.0","source":"https://ambientcg.com/view?id=Ice002","mirror":"https://github.com/Papyszoo/CC0-Public-Domain-Textures/blob/fcc4ff97a5a843dc2e242ec9e195389bc46ed7d2/packs/ambientcg-textures/textures/Ice002/Ice002_1K-PNG_Color_preview.png","blob":"52e3ca362129767499aebce71fc844e580796465","file":"assets/voxel-r31/ice.png","state":"candidate_preview_acquired"},{"id":"snow_block","asset":"snow_02","provider":"polyhaven","technique":"surface_reference","width":256,"height":256,"license":"CC0-1.0","source":"https://polyhaven.com/a/snow_02","mirror":"https://github.com/Papyszoo/CC0-Public-Domain-Textures/blob/fcc4ff97a5a843dc2e242ec9e195389bc46ed7d2/packs/polyhaven-textures/textures/snow_02/snow_02_albedo_preview.png","blob":"e94e14c12ba4f26e8fd4f2ac9936260d287e1775","file":"assets/voxel-r31/snow_block.png","state":"candidate_preview_acquired"},{"id":"lava","asset":"Lava004","provider":"ambientcg","technique":"procedural","width":256,"height":256,"license":"CC0-1.0","source":"https://ambientcg.com/view?id=Lava004","mirror":"https://github.com/Papyszoo/CC0-Public-Domain-Textures/blob/fcc4ff97a5a843dc2e242ec9e195389bc46ed7d2/packs/ambientcg-textures/textures/Lava004/Lava004_1K-PNG_Color_preview.png","blob":"fb2ed038f2a73bdb48c21de3dddc0f78a64d0c1a","file":"assets/voxel-r31/lava.png","state":"candidate_preview_acquired"},{"id":"clay","asset":"Clay001","provider":"ambientcg","technique":"procedural","width":256,"height":256,"license":"CC0-1.0","source":"https://ambientcg.com/view?id=Clay001","mirror":"https://github.com/Papyszoo/CC0-Public-Domain-Textures/blob/fcc4ff97a5a843dc2e242ec9e195389bc46ed7d2/packs/ambientcg-textures/textures/Clay001/Clay001_1K-PNG_Color_preview.png","blob":"a86f2e0aaefad7f4bd0e6259be3bebf5b458c95c","file":"assets/voxel-r31/clay.png","state":"candidate_preview_acquired"},{"id":"oak_planks","asset":"oak_wood_planks","provider":"polyhaven","technique":"surface_reference","width":256,"height":256,"license":"CC0-1.0","source":"https://polyhaven.com/a/oak_wood_planks","mirror":"https://github.com/Papyszoo/CC0-Public-Domain-Textures/blob/fcc4ff97a5a843dc2e242ec9e195389bc46ed7d2/packs/polyhaven-textures/textures/oak_wood_planks/oak_wood_planks_albedo_preview.png","blob":"732192826ea16012af8da09125c7ff7bb28e589f","file":"assets/voxel-r31/oak_planks.png","state":"candidate_preview_acquired"},{"id":"bricks","asset":"brick_wall_001","provider":"polyhaven","technique":"surface_reference","width":256,"height":256,"license":"CC0-1.0","source":"https://polyhaven.com/a/brick_wall_001","mirror":"https://github.com/Papyszoo/CC0-Public-Domain-Textures/blob/fcc4ff97a5a843dc2e242ec9e195389bc46ed7d2/packs/polyhaven-textures/textures/brick_wall_001/brick_wall_001_albedo_preview.png","blob":"f6f38983b747ee97f158d91cb002e0cba94c733d","file":"assets/voxel-r31/bricks.png","state":"candidate_preview_acquired"}];
function bundledReference(id){return referenceCatalog.find(x=>x.id===id)||null;}
function validVoxel(v){return v&&voxelCatalog.some(a=>a.id===v.id)&&typeof v.low==='string'&&v.low.length===48*48*6&&/^[0-9a-f]+$/i.test(v.low);}
function normalize(o={}){const n=(k,d,a,b)=>typeof o[k]==='number'&&Number.isFinite(o[k])?clamp(o[k],a,b):d;return {...(validVoxel(o.voxel)?{voxel:{id:o.voxel.id,physical:o.voxel.physical===true,low:o.voxel.low,source:String(o.voxel.source||'').slice(0,500),license:String(o.voxel.license||'').slice(0,100)}}:{}),...(validReference(o.reference)?{reference:{version:1,pyramid:Object.fromEntries([4,8,16,32,64,128,256].filter(n=>typeof o.reference.pyramid[n]==='string'&&o.reference.pyramid[n].length===n*n*6&&/^[0-9a-f]+$/i.test(o.reference.pyramid[n])).map(n=>[n,o.reference.pyramid[n]]))}}:{}),schema:o.schema===2||materialCatalog.some(m=>m.id===o.kind)?2:1,detail:n('detail',.65,0,1),relief:n('relief',.6,0,1),strokes:strokes(o.strokes),kind:allKinds.includes(o.kind)?o.kind:'stone',level:Math.round(n('level',5,1,10)),seed:Math.round(n('seed',42,0,2147483647)),cols:Math.round(n('cols',6,2,24)),rows:2*Math.round(n('rows',8,2,24)/2),joint:n('joint',.045,.005,.15),irregular:n('irregular',.25,0,1),wear:n('wear',.2,0,1),moss:n('moss',.15,0,1),wet:n('wet',.1,0,1),rough:n('rough',.7,.04,1),metal:n('metal',o.kind==='metal'?1:0,0,1),color:typeof o.color==='string'&&/^#[0-9a-f]{6}$/i.test(o.color)?o.color:'#85796b'};}
function hash(x,y,s){let h=Math.imul(x,374761393)^Math.imul(y,668265263)^Math.imul(s,1274126177);h=Math.imul(h^(h>>>13),1274126177);return ((h^(h>>>16))>>>0)/4294967295;}
function noise(u,v,n,s){const x=u*n,y=v*n,i=Math.floor(x),j=Math.floor(y),a=smooth(x-i),b=smooth(y-j);const at=(x,y)=>hash(mod(x,n),mod(y,n),s);return mix(mix(at(i,j),at(i+1,j),a),mix(at(i,j+1),at(i+1,j+1),a),b);}
function legacySample(p,u,v){u=mod(u,1);v=mod(v,1);const n=noise(u,v,16,p.seed),fine=noise(u,v,64,p.seed+1),macro=noise(u,v,4,p.seed+2);let h=.5,shade=1,j=0;
if(['stone','brick','tile'].includes(p.kind)){let y=v*p.rows,x=u*p.cols+(p.kind==='tile'?0:(Math.floor(y)%2)*.5);if(p.kind==='stone'){x+=(noise(u,v,8,p.seed+3)-.5)*p.irregular*.45;y+=(noise(u,v,8,p.seed+4)-.5)*p.irregular*.35;}const a=x-Math.floor(x),b=y-Math.floor(y),edge=Math.min(a,1-a,b,1-b);j=1-smooth(clamp((edge-p.joint)/(p.joint+.04)));h=mix(.10,.72+(n-.5)*.16,1-j);shade=mix(.5,.88+.25*hash(mod(Math.floor(x),p.cols),mod(Math.floor(y),p.rows),p.seed),1-j);}
else if(p.kind==='wood'){const x=u*p.cols,a=x-Math.floor(x);j=1-smooth(clamp(Math.min(a,1-a)/p.joint));const grain=Math.sin(2*Math.PI*(u*48+noise(u,v,8,p.seed)*2));h=.55+grain*.07-j*.25;shade=.82+.12*grain-.25*j;}
else if(p.kind==='fabric'){h=.5+.15*Math.sin(u*2*Math.PI*p.cols*4)*Math.sin(v*2*Math.PI*p.rows*4);shade=.8+h*.3;}
else if(p.kind==='metal'){h=.55+.025*Math.sin(u*2*Math.PI*64);shade=.9+.06*Math.sin(u*2*Math.PI*64);}
else {h=.5+(n-.5)*.19;shade=.87+.2*n;}
const advanced=p.level>=6;const moss=p.level>=7?clamp((macro-.42)*2.6)*p.moss:0,wet=advanced?clamp((n-.25)*1.5)*p.wet:0,wear=advanced?p.wear*clamp((fine-.4)*2):0;
h=clamp(h+(advanced?(fine-.5)*.06+wear*.05+moss*.08:0));const base=[1,3,5].map(i=>parseInt(p.color.slice(i,i+2),16)/255);let color=base.map((c,i)=>clamp(mix(c*shade*(1-wet*.32)+wear*.12,[.19,.30,.10][i],moss)));if(p.level===1)color=base;return applyBrushes(p,u,v,{color,height:h,rough:clamp(p.rough+wear*.22+moss*.18-wet*.45,.04,1),metal:clamp(p.metal*(1-moss)*(1-wear)*(1-j)),ao:clamp(.55+.45*h),mask:moss});}

const profiles=[
 ['Cor uniforme',0,'cor base'],
 ['Diffuse retrô',256,'cor e padrão simplificado'],
 ['Padrão tilável',512,'juntas, variação por peça e padrão; lightmap externo'],
 ['Altura e normal',1024,'relevo de bordas e cavidades'],
 ['PBR básico',1024,'albedo, roughness, metallic, AO aproximado'],
 ['Microdetalhe e desgaste',2048,'poros, fibras, abrasão e umidade'],
 ['Camadas procedurais',2048,'máscaras por material, musgo, oxidação e depósitos'],
 ['Displacement',4096,'altura macro e micro; aplicar à malha validada'],
 ['Referência real',4096,'prévia procedural multiescala; scan/GI não integrados'],
 ['Cinemático',8192,'prévia procedural fina; bake e path tracing externos']
];
const presets={stone:['#898478',.83,0],brick:['#a45b40',.78,0],wood:['#8d5a32',.58,0],metal:['#959da5',.32,1],concrete:['#99968e',.88,0],tile:['#c1b49c',.24,0],fabric:['#536b87',.94,0]};
function preset(kind,level=5,seed=42){const extra=materialCatalog.find(m=>m.id===kind),[color,rough,metal]=extra?[extra.color,extra.rough,extra.metal]:presets[kind]||presets.stone;return normalize({schema:2,kind,level,seed,color,rough,metal});}
function rgb(s){return [1,3,5].map(i=>parseInt(s.slice(i,i+2),16)/255);}
function voronoi(u,v,n,m,seed,jitter){const x=u*n,y=v*m,ix=Math.floor(x),iy=Math.floor(y);let a=Infinity,b=Infinity,id=0;for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){const i=ix+dx,j=iy+dy,ii=mod(i,n),jj=mod(j,m),px=i+.5+(hash(ii,jj,seed)-.5)*jitter,py=j+.5+(hash(ii,jj,seed+1)-.5)*jitter,d=(x-px)**2+(y-py)**2;if(d<a){b=a;a=d;id=hash(ii,jj,seed+2);}else if(d<b)b=d;}return {edge:(Math.sqrt(b)-Math.sqrt(a))*.5,id};}
function pattern(p,u,v){
 const n=noise(u,v,12,p.seed+1),low=noise(u,v,4,p.seed+2),d=p.detail,level=p.level;let edge=1,shade=1,height=.5,cavity=0,structure=0;
 if(p.kind==='stone'&&level>=3){const q=voronoi(u,v,p.cols,p.rows,p.seed,.25+.65*p.irregular);edge=q.edge+(n-.5)*.06*p.irregular;shade=.80+.35*q.id;height=.62+.13*q.id+(n-.5)*.12;}
 else if(['stone','brick','tile'].includes(p.kind)){
  const y=v*p.rows,x=u*p.cols+(p.kind==='tile'?0:(Math.floor(y)%2)*.5),a=mod(x,1),b=mod(y,1);
  edge=Math.min(a,1-a,b,1-b);const id=hash(mod(Math.floor(x),p.cols),mod(Math.floor(y),p.rows),p.seed);
  shade=level===2?.88+.18*id:.78+.38*id;height=.67+(n-.5)*.08;
 }else if(p.kind==='wood'){
  const x=u*p.cols,a=mod(x,1),id=hash(Math.floor(x),0,p.seed),warp=noise(u,v,8,p.seed+4)-.5;
  edge=Math.min(a,1-a);const grain=Math.sin(2*Math.PI*(u*48+warp*(level>=3?3:0))),grain2=Math.sin(2*Math.PI*(u*97+warp*4));
  shade=.83+.19*id+.12*grain+(level>=3?.045*grain2:0);height=.55+.055*grain+.025*grain2;structure=grain;
 }else if(p.kind==='fabric'){
  const x=u*p.cols*4,y=v*p.rows*4,a=Math.sin(Math.PI*x)**2,b=Math.sin(Math.PI*y)**2;
  // Alternating smooth over-under weave; even repeat counts ensure periodic parity.
  const over=.5+.5*Math.cos(Math.PI*x)*Math.cos(Math.PI*y),thread=mix(a,b,over);shade=.78+.23*thread;height=.4+.28*thread;structure=thread;
 }else if(p.kind==='metal'){
  const grain=noise(u,v,32,p.seed+3),line=Math.sin(2*Math.PI*(u*64+low*.08));shade=.90+.09*grain+.035*line;height=.53+.018*line;structure=line;
 }else {shade=.82+.30*n;height=.50+.16*(n-.5);}
 if(['stone','brick','tile','wood'].includes(p.kind)){
  const width=p.joint,bevel=level>=4?.12*p.relief+.025:.015;
  const face=smooth(clamp((edge-width)/bevel));cavity=1-face;height=mix(.13,height,face);
  // Separate grout color from the material, rather than darkening everything.
  shade=mix(.70,shade,face);
 }
 return {shade,height,cavity,structure,n,low};
}
// R40: independent periodic procedural surfaces. Values are illustrative, not measured material scans.
function catalogSample(p,u,v){
 u=mod(u,1);v=mod(v,1);const L=p.level,base=rgb(p.color),s=p.seed;
 if(L===1)return applyBrushes(p,u,v,{color:base,height:.5,rough:p.rough,metal:p.metal,ao:1,mask:0});
 const a=noise(u,v,5,s+401),b=noise(u,v,23,s+402),c=L>=6?noise(u,v,96,s+403):b,d=L>=9?noise(u,v,192,s+404):c,
 q=(x)=>smooth(clamp(x)),wave=(x)=>Math.sin(2*Math.PI*x),grain=(n)=>wave(n*u+(a-.5)*.8);
 let tint=base.slice(),h=.5,rough=p.rough,metal=p.metal,mask=0,variation=0;
 switch(p.kind){
 case 'marble':{const vein=q((.18-Math.abs(wave(3*u+2*v+1.35*a+.30*b)))*5);tint=base.map((x,i)=>mix(x,[.28,.32,.36][i],vein*.75));h=.5-vein*.022;rough+=vein*.12;mask=vein;variation=(a-.5)*.10;break;}
 case 'granite':{const g=voronoi(u,v,28,28,s+405,.9),mica=q((g.id-.72)*4),quartz=q((.32-g.id)*5);tint=base.map((x,i)=>mix(mix(x,[.16,.16,.17][i],mica*.8),[.78,.75,.72][i],quartz*.7));h=.48+.09*g.id-.07*(1-q(g.edge/.10));rough+=.14*(g.id-.5);mask=mica;variation=(b-.5)*.12;break;}
 case 'slate':{const seam=q((.22-Math.abs(wave(7*v+2*u+a*.45)))*4);h=.5-.19*seam+.05*(b-.5);rough+=seam*.12;mask=seam;variation=.14*(a-.5)-.24*seam;break;}
 case 'bark':{const furrow=q((.30-Math.abs(grain(10)))*3);h=.55-.26*furrow+.14*(a-.5);rough+=.12*furrow;mask=furrow;variation=-.4*furrow+.28*(a-.5);break;}
 case 'cork':{const g=voronoi(u,v,35,35,s+406,.95),pore=q((.13-g.edge)*6);h=.55-.22*pore+.1*(g.id-.5);mask=pore;variation=.22*(g.id-.5)-.38*pore;rough+=.08*pore;break;}
 case 'leather':{const g=voronoi(u,v,35,27,s+407,.8),crease=1-q(g.edge/.10);h=.56-.13*crease+.035*(b-.5);rough+=.12*crease;mask=crease;variation=-.23*crease+.12*(a-.5);break;}
 case 'denim':{const weave=.5+.5*wave(42*u+21*v),cross=.5+.5*wave(36*v);h=.43+.15*weave+.07*cross;variation=.22*(weave-.5)+.12*(cross-.5);rough+=.06*(1-weave);mask=weave;break;}
 case 'rubber':{const cell=voronoi(u,v,55,55,s+408,.75),pore=1-q(cell.edge/.07);h=.51-.055*pore;variation=.08*(b-.5)-.10*pore;rough+=.09*pore;mask=pore;break;}
 case 'copper':case 'brass':case 'rusted_steel':{const oxidation=q((.6*a+.4*b-.35)*2.3)*(p.kind==='rusted_steel'?.85:p.wear);const patina=p.kind==='copper'?[.14,.39,.32]:p.kind==='brass'?[.29,.30,.15]:[.52,.22,.075];tint=base.map((x,i)=>mix(x,patina[i],oxidation));h=.5+.08*oxidation+.012*grain(70);rough=mix(rough,.88,oxidation);metal*=1-oxidation;mask=oxidation;variation=.06*(b-.5);break;}
 case 'brushed_aluminum':{const line=wave(82*u+.35*a);h=.5+.012*line;rough+=.12*line;variation=.10*line+.04*(b-.5);mask=Math.abs(line)*.25;break;}
 case 'porcelain':{const crack=1-q(voronoi(u,v,11,11,s+409,.9).edge/.035),age=crack*p.wear;h=.5-.025*age;tint=base.map((x,i)=>mix(x,[.45,.39,.32][i],age*.55));rough+=.24*age;mask=age;variation=.035*(b-.5);break;}
 case 'carbon_fiber':{const x=u*16,y=v*16,over=.5+.5*Math.cos(Math.PI*x)*Math.cos(Math.PI*y),thread=mix(Math.sin(Math.PI*x)**2,Math.sin(Math.PI*y)**2,over);h=.48+.04*thread;variation=.40*(thread-.5);rough+=.13*(1-thread);mask=thread;break;}
 default:throw Error('Material de catálogo inválido');
 }
 const t=smooth((L-1)/9),detail=L>=6?p.detail*t:0,wet=L>=6?p.wet*q((b-.32)*2):0;
 tint=tint.map((x,i)=>clamp(mix(base[i],x,.35+.65*t)+variation*(.25+.75*t)+detail*.055*(c-.5)-wet*.12*x));
 h=L>=4?clamp(.5+(h-.5)*p.relief*t+(c-.5)*detail*.025+(d-.5)*detail*.012):.5;
 rough=L>=5?clamp(mix(p.rough,rough,t)+detail*.08*(c-.5)-wet*.22,.04,1):p.rough;
 metal=L>=5?clamp(mix(p.metal,metal,t)):p.metal;
 return applyBrushes(p,u,v,{color:tint,height:h,rough,metal,ao:clamp(1-Math.max(0,.5-h)*.65),mask:clamp(mask*t)});
}
function modernSample(p,u,v){
 if(materialCatalog.some(m=>m.id===p.kind))return catalogSample(p,u,v);
 u=mod(u,1);v=mod(v,1);const L=p.level,base=rgb(p.color);
 if(L===1)return applyBrushes(p,u,v,{color:base,height:.5,rough:p.rough,metal:p.metal,ao:1,mask:0});
 const t=pattern(p,u,v),d=p.detail,k=p.kind;
 let height=t.height,rough=p.rough,metal=p.metal,color=base.map(x=>clamp(x*t.shade)),mask=0;
 if(['stone','brick','tile'].includes(k))color=color.map((x,i)=>mix(x,[.34,.32,.29][i],t.cavity*.85));
 if(k==='wood')color=color.map((x,i)=>mix(x,[.20,.13,.075][i],t.cavity*.75));
 if(L>=3){const a=noise(u,v,23,p.seed+11)-.5;color=color.map(x=>clamp(x+a*.065*d*(1-t.cavity)));}
 if(L>=4){height=.5+(height-.5)*(.25+.75*p.relief);}
 if(L>=5){const variation=(t.n-.5)*.10;rough=clamp(p.rough+variation+t.cavity*.22,.04,1);metal=p.metal*(1-t.cavity);}
 if(L>=6){
  const grain=noise(u,v,96,p.seed+12)-.5,pore=smooth(clamp((noise(u,v,48,p.seed+13)-.65)*4)),wear=p.wear*smooth(clamp((t.n-.38)*2)),wet=p.wet*smooth(clamp((t.low-.3)*2));
  const depth=k==='metal'?.017:k==='tile'?.025:k==='fabric'?.07:.105;
  height+=d*(grain*.045-pore*depth)*(1-t.cavity);rough=clamp(rough+wear*.14-wet*.32+grain*.12*d,.04,1);
  color=color.map(x=>clamp(x*(1-wet*.25)+wear*.055+grain*.075*d));mask=Math.max(wear,wet);
 }
 if(L>=7){
  const deposit=clamp((noise(u,v,7,p.seed+17)*.65+t.cavity*.35-.37)*2.2)*p.moss;
  const tint=k==='metal'?[.46,.19,.075]:['stone','brick','concrete'].includes(k)?[.22,.32,.13]:[.53,.43,.31];
  color=color.map((x,i)=>mix(x,tint[i],deposit*.8));height+=deposit*.065;rough=mix(rough,.88,deposit);metal*=1-deposit;mask=Math.max(mask,deposit);
 }
 if(L>=8){const fractured=(noise(u,v,9,p.seed+19)-.5)*.12+(noise(u,v,36,p.seed+20)-.5)*.04;height+=fractured*d*p.relief*(1-t.cavity);}
 if(L>=9){const veins=noise(u,v,5,p.seed+21)*.6+noise(u,v,19,p.seed+22)*.3+noise(u,v,77,p.seed+23)*.1-.5;color=color.map((x,i)=>clamp(x+veins*.12*d*(1-t.cavity)*(i===2?.7:1)));rough=clamp(rough+veins*.13*d,.04,1);}
 if(L>=10){const micro=noise(u,v,192,p.seed+24)-.5;const spec=noise(u,v,127,p.seed+25)-.5;height+=micro*.025*d*p.relief;rough=clamp(rough+spec*.065*d,.04,1);color=color.map(x=>clamp(x+micro*.025*d));}
 height=clamp(height);const result=applyBrushes(p,u,v,{color,height,rough:clamp(rough,.04,1),metal:clamp(metal),ao:1,mask});
 // Approximate cavity occlusion, not baked lighting or an AO measurement.
 result.ao=clamp(1-t.cavity*.32-Math.max(0,.5-result.height)*.18);
 return result;
}
function refColor(r,u,v,n){const x=mod(u,1)*n-.5,y=mod(v,1)*n-.5,ix=Math.floor(x),iy=Math.floor(y),a=x-ix,b=y-iy;const at=(i,j,k)=>parseInt(r.pyramid[n].slice((mod(j,n)*n+mod(i,n))*6+k*2,(mod(j,n)*n+mod(i,n))*6+k*2+2),16)/255;return [0,1,2].map(k=>mix(mix(at(ix,iy,k),at(ix+1,iy,k),a),mix(at(ix,iy+1,k),at(ix+1,iy+1,k),a),b));}
function referenceSample(p,u,v){u=mod(u,1);v=mod(v,1);const L=p.level,target=[1,4,8,16,32,64,128,256,256,256][L-1],n=[4,8,16,32,64,128,256].filter(n=>n<=Math.max(4,target)&&p.reference.pyramid[n]).at(-1),base=rgb(p.color),c=L===1?base:refColor(p.reference,u,v,n),lum=a=>a[0]*.2126+a[1]*.7152+a[2]*.0722,coarse=refColor(p.reference,u,v,4),contrast=lum(c)-lum(coarse);const detailed=!!p.reference.pyramid[64];let height=L>=4&&!detailed?clamp(.5+contrast*.8*p.relief):.5; if(L>=6&&!detailed)height=clamp(height+(noise(u,v,96,p.seed+50)-.5)*.015*p.detail);return applyBrushes(p,u,v,{color:c,height,rough:p.rough,metal:p.metal,ao:1,mask:0});}
// R28: independent procedural hypotheses, never inferred as measured maps from a photograph.
const physicalKinds=['ice','snow_block','lava','water'];
function physicalFields(p,u,v,time=0){
 const k=p.voxel?.id;if(!physicalKinds.includes(k))throw Error('Receita física R28 indisponível');
 if(!Number.isFinite(u)||!Number.isFinite(v)||!Number.isFinite(time))throw Error('Coordenada inválida');
 u=mod(u,1);v=mod(v,1);const s=p.seed,a=smooth(clamp((p.level-3)/7)),b=noise(u,v,8,s+101),f=noise(u,v,64,s+102),g=noise(u,v,128,s+103);
 let height=.5,rough=p.rough,transmission=0,emission=0,scatter=0,ior=1,mask=0;
 if(k==='ice'){
  const edge=voronoi(u,v,7,7,s+104,.8).edge;
  const fissure=1-smooth(clamp(edge/.075)),frost=smooth(clamp((b-.47)*4));mask=fissure;
  height=.5-a*(.12*fissure+.025*(f-.5));rough=mix(p.rough,.07+.55*frost+.15*fissure,a);
  transmission=a*clamp(.88-.65*frost-.25*fissure);scatter=a*(.06+.45*frost);ior=1.31;
 }else if(k==='snow_block'){
  const crystal=noise(u,v,48,s+105),grain=.6*f+.4*g;
  height=.5+a*(.18*(crystal-.5)+.10*(grain-.5));rough=mix(p.rough,.78+.2*grain,a);
  scatter=a*(.70+.25*crystal);ior=1.31;
 }else if(k==='lava'){
  const q=voronoi(u,v,6,6,s+106,.8),edge=q.edge+.035*(b-.5);
  const channel=1-smooth(clamp((edge-.025)/.12));mask=channel;
  height=.5+a*(.18*(1-channel)+.08*(f-.5)-.13*channel);
  rough=mix(p.rough,.26+.58*(1-channel),a);emission=a*channel*(.82+.18*Math.sin(2*Math.PI*(time*.2+q.id))**2);
 }else{
  const t=mod(time,20)/20;
  const wave=.55*Math.sin(2*Math.PI*(4*u+3*v+t*5))+.35*Math.sin(2*Math.PI*(7*u-5*v-t*7))+.1*Math.sin(2*Math.PI*(13*v+t*3));
  height=.5+a*.10*wave;rough=mix(p.rough,.045+.12*f,a);transmission=.94*a;ior=1.333;
 }
 return {height:clamp(height),rough:clamp(rough,.04,1),transmission:clamp(transmission),emission:clamp(emission),scatter:clamp(scatter),ior,mask:clamp(mask)};
}
// R30: independent solid-material hypotheses; keep R28 optical materials unchanged.
const solidKinds=['stone','cobblestone','bricks','oak_planks','dirt','grass_block','sand','clay'];
const supportedPhysicalKinds=[...physicalKinds,...solidKinds];
function solidFields(p,u,v){
 const k=p.voxel?.id;if(!solidKinds.includes(k))throw Error('Receita sólida indisponível');
 if(!Number.isFinite(u)||!Number.isFinite(v))throw Error('Coordenada inválida');
 u=mod(u,1);v=mod(v,1);
 const s=p.seed,L=p.level,a=smooth(clamp((L-3)/7))*p.relief,detail=smooth(clamp((L-5)/5))*p.detail;
 const low=noise(u,v,4,s+301),mid=noise(u,v,16,s+302),fine=noise(u,v,96,s+303),micro=noise(u,v,192,s+304);
 let h=.5,r=p.rough,mask=0;
 if(k==='stone'){
  const fracture=1-smooth(clamp(voronoi(u,v,5,7,s+305,.9).edge/.065));
  h=.5+.22*(low-.5)+.1*(mid-.5)-.12*fracture+.07*detail*(fine-.5);
  r=.69+.24*mid+.05*fracture;mask=fracture;
 }else if(k==='cobblestone'){
  const q=voronoi(u,v,p.cols,p.rows,s+306,.82);
  const face=smooth(clamp((q.edge-p.joint*.6)/.13));
  h=.15+face*(.53+.12*q.id+.06*(mid-.5)+.06*detail*(fine-.5));
  r=mix(.94,.65+.24*mid,face);mask=1-face;
 }else if(k==='bricks'){
  const y=v*p.rows,x=u*p.cols+(Math.floor(y)%2)*.5;
  const edge=Math.min(mod(x,1),1-mod(x,1),mod(y,1),1-mod(y,1));
  const face=smooth(clamp((edge-p.joint)/.085));
  const pore=smooth(clamp((fine-.60)*3));
  h=.17+face*(.53+.06*(mid-.5)-.09*detail*pore);
  r=mix(.94,.72+.20*fine,face);mask=1-face;
 }else if(k==='oak_planks'){
  const x=u*p.cols,edge=Math.min(mod(x,1),1-mod(x,1)),face=smooth(clamp((edge-p.joint*.5)/.065));
  const warp=(noise(u,v,5,s+307)-.5)*.5;
  const grain=.65*Math.sin(2*Math.PI*(32*u+warp))+.35*Math.sin(2*Math.PI*(79*u+warp*2));
  h=.23+face*(.33+.09*grain+.018*detail*(micro-.5));
  r=mix(.83,.48+.15*(grain*.5+.5),face);mask=1-face;
 }else if(k==='dirt'){
  const q=voronoi(u,v,20,20,s+308,.95),clod=smooth(clamp(q.edge/.22));
  h=.5+.17*(low-.5)+.15*(clod-.5)+.10*detail*(fine-.5);
  r=.85+.12*fine;mask=1-clod;
 }else if(k==='grass_block'){
  const blades=noise(u,v,64,s+309),patch=smooth(clamp((low-.25)*1.8));
  h=.4+patch*(.18+.13*(blades-.5))+.06*detail*(micro-.5);
  r=.82+.13*blades;mask=patch;
 }else if(k==='sand'){
  const ripple=Math.sin(2*Math.PI*(4*v+2*u+.10*Math.sin(2*Math.PI*u)));
  const grain=.65*fine+.35*micro;
  h=.5+.045*ripple+.13*detail*(grain-.5);
  r=.87+.10*grain;mask=grain;
 }else{
  const crack=1-smooth(clamp(voronoi(u,v,9,9,s+310,.9).edge/.045));
  const dry=(1-p.wet)*smooth(clamp((low-.25)*2));
  h=.5+.09*(mid-.5)-.13*dry*crack+.025*detail*(micro-.5);
  r=mix(.80+.15*fine,.22+.16*mid,p.wet);mask=crack*dry;
 }
 const height=clamp(mix(.5,h,a)),rough=clamp(mix(p.rough,r,smooth(clamp((L-3)/7))),.04,1);
 return {height,rough,mask:clamp(mask*a),ao:clamp(1-Math.max(0,.5-height)*.6),transmission:0,emission:0,scatter:0,ior:1};
}
function mapsFor(input){const p=normalize(input),maps=available(p.level);return p.voxel?.physical&&physicalKinds.includes(p.voxel.id)&&p.level>=4?[...maps,'transmission','emission','scatter']:maps;}
function voxelSample(p,u,v,time=0){
 u=mod(u,1);v=mod(v,1);const L=p.level,i=(Math.floor(v*48)*48+Math.floor(u*48))*6;
 const low=[0,1,2].map(k=>parseInt(p.voxel.low.slice(i+k*2,i+k*2+2),16)/255);
 const linear=x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4,srgb=x=>x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055;
 let color=low;
 if(L>1&&p.reference){const wanted=[4,8,16,16,32,64,128,256,256,256][L-1],n=[4,8,16,32,64,128,256].filter(q=>q<=wanted&&p.reference.pyramid[q]).at(-1);
 const hi=refColor(p.reference,u,v,n),w=smooth((L-1)/9);
 color=low.map((x,k)=>clamp(srgb(mix(linear(x),linear(hi[k]),w))));}
 const fields=p.voxel.physical?(physicalKinds.includes(p.voxel.id)?physicalFields(p,u,v,time):solidKinds.includes(p.voxel.id)?solidFields(p,u,v):{height:.5,rough:p.rough,mask:0}):{height:.5,rough:p.rough,mask:0};
 return applyBrushes(p,u,v,{color,metal:0,ao:1,...fields});
}
function voxelRecipe(id,low,reference=null,source='',license=''){
 const entry=voxelCatalog.find(x=>x.id===id);if(!entry||!validVoxel({id,low}))throw Error('Âncora voxel inválida');
 if(reference!==null&&!validReference(reference))throw Error('Referência N10 inválida');
 return normalize({...preset(entry.kind,reference?10:1),rough:entry.rough,voxel:{id,low,source,license},reference});
}
function sample(p,u,v,time=0){if(p.voxel)return voxelSample(p,u,v,time);if(p.reference)return referenceSample(p,u,v);return p.schema===2?modernSample(p,u,v):legacySample(p,u,v);}
function mipmap(data,n,map='albedo'){
 if(!Number.isInteger(n)||n<2||n%2||data.length!==n*n*4)throw Error('Mapa inválido para mipmap');
 const size=n/2,out=new Uint8ClampedArray(size*size*4),linear=x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4,srgb=x=>x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055;
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
  const ids=[(2*y*n+2*x)*4,(2*y*n+2*x+1)*4,((2*y+1)*n+2*x)*4,((2*y+1)*n+2*x+1)*4],i=(y*size+x)*4;
  let c=[0,1,2].map(k=>ids.reduce((s,j)=>s+(map==='albedo'?linear(data[j+k]/255):data[j+k]/255),0)/4);
  if(map==='normal'){c=c.map(v=>v*2-1);const l=Math.hypot(...c);c=l>1e-8?c.map(v=>.5+.5*v/l):[.5,.5,1];}else if(map==='albedo')c=c.map(srgb);
  out.set([...c.map(v=>Math.round(clamp(v)*255)),255],i);
 }return {size,data:out};
}
function inspectProfile(input){const p=normalize(input),missing=[];if(p.voxel)return {schema:p.schema,level:p.level,target:p.reference?256:48,nativeMax:2048,capability:p.reference?'Transição voxel → referência de cor até 256px':'Âncora voxel N1; importe a referência N10',missing:['mapas físicos medidos e render N10 não homologados'],certified:false};if(p.level>=3)missing.push('lightmap de cena/UV1');if(p.level>=5)missing.push('render PBR integrado');if(p.level>=8)missing.push('displacement no runtime');if(p.level>=9)missing.push('scan real, GI e streaming');if(p.level>=10)missing.push('bake high-low e path tracing');return {schema:p.schema,level:p.level,target:levels[p.level-1],nativeMax:2048,capability:profiles[p.level-1][2],missing,certified:false};}


function preview(input,size=128,{light=[-.5,.65,1],exposure=1,time=0,optical=true}={}){
 const p=normalize(input);if(![64,128,256,512].includes(size)||!Array.isArray(light)||light.length!==3||!light.every(Number.isFinite)||light[2]<=0||!Number.isFinite(exposure)||exposure<=0||exposure>3||!Number.isFinite(time)||typeof optical!=='boolean')throw Error('Prévia inválida');
 const unit=v=>{const n=Math.hypot(...v);return v.map(x=>x/n);},dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),L=unit(light),H=unit([L[0],L[1],L[2]+1]),V=[0,0,1],linear=x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4,srgb=x=>x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055;
 const fields=new Array(size*size);for(let y=0;y<size;y++)for(let x=0;x<size;x++)fields[y*size+x]=sample(p,(x+.5)/size,(y+.5)/size,time);
 const at=(x,y)=>fields[mod(y,size)*size+mod(x,size)].height,out=new Uint8ClampedArray(size*size*4);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
  const i=y*size+x,s=fields[i],dx=p.level>=4?(at(x+1,y)-at(x-1,y))*size*.025:0,dy=p.level>=4?(at(x,y+1)-at(x,y-1))*size*.025:0,N=unit([-dx,dy,1]);
  const nl=Math.max(0,dot(N,L)),nv=Math.max(.0001,dot(N,V)),nh=Math.max(0,dot(N,H)),vh=Math.max(0,dot(V,H)),base=s.color.map(linear),rough=clamp(s.rough,.04,1),metal=p.level>=5?s.metal:0,alpha=rough*rough,a2=alpha*alpha,den=nh*nh*(a2-1)+1,D=a2/(Math.PI*den*den),k=(rough+1)**2/8,G1=t=>t/(t*(1-k)+k),visibility=G1(nv)*G1(nl);
  // R32: illustrative optical compositing on a checkerboard, not refraction/ray tracing.
  const opticalActive=optical&&p.level>=4&&p.voxel?.physical&&physicalKinds.includes(p.voxel.id);
  const eta=opticalActive&&s.ior>1?s.ior:1.5,dielectric=((eta-1)/(eta+1))**2;
  const transmission=opticalActive?clamp(s.transmission||0):0,scatter=opticalActive?clamp(s.scatter||0):0,emission=opticalActive?clamp(s.emission||0):0;
  const xx=x-Math.round(dx*size*.035),yy=y+Math.round(dy*size*.035);
  const checker=(Math.floor(xx/(size/8))+Math.floor(yy/(size/8)))%2===0?.72:.23;
  const c=base.map((b,channel)=>{const F0=mix(opticalActive?dielectric:.04,b,metal),F=F0+(1-F0)*(1-vh)**5,diff=(1-F)*(1-metal)*b/Math.PI,spec=D*visibility*F/Math.max(.0001,4*nv*nl);let radiance=p.level>=5?(.24*b*(1-metal)+.12*F0)*s.ao+2.4*nl*(diff+spec):b*(.28+.85*nl);
   if(opticalActive){
    const pass=transmission*(1-F)*(1-scatter*.65);
    radiance=radiance*(1-pass)+checker*(.45+.55*b)*pass;
    radiance+=scatter*(.10+.18*nl)*(.55+.45*b);
    // Lava emits warm light independently of the external directional light.
    radiance+=emission*[1.65,.48,.055][channel];
   }
   return Math.round(clamp(srgb(Math.max(0,radiance*exposure)))*255);});
  out.set([...c,255],i*4);
 }return out;
}
function previewCanvas(input,size=128,options){const c=document.createElement('canvas');c.width=c.height=size;c.getContext('2d').putImageData(new ImageData(preview(input,size,options),size,size),0,0);return c;}

function available(level){return level===1?['albedo']:level<4?['albedo']:level===4?['albedo','height','normal']:level<6?['albedo','height','normal','roughness','metallic','ao']:['albedo','height','normal','roughness','metallic','ao','mask'];}
function render(input,size,map='albedo'){const p=normalize(input);if(![64,128,256,512,1024,2048].includes(size))throw Error('Resolução nativa suportada: 64 a 2048');if(!mapsFor(p).includes(map))throw Error('Mapa indisponível neste nível');const out=new Uint8ClampedArray(size*size*4);let heights;if(map==='normal'){heights=new Float32Array(size*size);for(let y=0;y<size;y++)for(let x=0;x<size;x++)heights[y*size+x]=sample(p,(x+.5)/size,(y+.5)/size).height;}
for(let y=0;y<size;y++)for(let x=0;x<size;x++){let c;const i=y*size+x;if(map==='normal'){const at=(a,b)=>heights[mod(b,size)*size+mod(a,size)],dx=(at(x+1,y)-at(x-1,y))*size*.025,dy=(at(x,y+1)-at(x,y-1))*size*.025,l=Math.hypot(dx,dy,1);c=[.5-.5*dx/l,.5+.5*dy/l,.5+.5/l];}else{const s=sample(p,(x+.5)/size,(y+.5)/size);const v=map==='roughness'?s.rough:map==='metallic'?s.metal:s[map];c=map==='albedo'?s.color:[v,v,v];}out.set([Math.round(c[0]*255),Math.round(c[1]*255),Math.round(c[2]*255),255],i*4);}return out;}
// R41: native sampling in bounded horizontal strips, including wrapped normal-map borders.
const nativeSizes=[64,128,256,512,1024,2048,4096,8192];
function renderRows(input,size,map,start,count){
 if(!nativeSizes.includes(size)||!Number.isInteger(start)||!Number.isInteger(count)||start<0||count<1||count>64||start+count>size)throw Error('Faixa de textura inválida');
 const p=normalize(input);if(!mapsFor(p).includes(map))throw Error('Mapa indisponível neste nível');
 const out=new Uint8ClampedArray(size*count*4);
 if(map==='albedo'&&p.level===1&&!p.voxel&&!p.reference&&!p.strokes.length){
  const c=sample(p,0,0).color.map(x=>Math.round(x*255)),row=new Uint8ClampedArray(size*4);
  for(let i=0;i<row.length;i+=4){row[i]=c[0];row[i+1]=c[1];row[i+2]=c[2];row[i+3]=255;}
  for(let y=0;y<count;y++)out.set(row,y*row.length);return out;
 }
 let heights;
 if(map==='normal'){
  heights=new Float32Array(size*(count+2));
  for(let y=-1;y<=count;y++){const v=(mod(start+y,size)+.5)/size;for(let x=0;x<size;x++)heights[(y+1)*size+x]=sample(p,(x+.5)/size,v).height;}
 }
 for(let y=0;y<count;y++)for(let x=0;x<size;x++){
  let c;
  if(heights){const j=(y+1)*size,dx=(heights[j+mod(x+1,size)]-heights[j+mod(x-1,size)])*size*.025,dy=(heights[j+size+x]-heights[j-size+x])*size*.025,l=Math.hypot(dx,dy,1);c=[.5-.5*dx/l,.5+.5*dy/l,.5+.5/l];}
  else{const s=sample(p,(x+.5)/size,(start+y+.5)/size),v=map==='roughness'?s.rough:map==='metallic'?s.metal:s[map];c=map==='albedo'?s.color:[v,v,v];}
  out.set([Math.round(c[0]*255),Math.round(c[1]*255),Math.round(c[2]*255),255],(y*size+x)*4);
 }
 return out;
}
function estimate(size,maps,mips=true){if(!Number.isInteger(size)||size<1||!Number.isInteger(maps)||maps<1)throw Error('Parâmetros inválidos');return size*size*maps*4*(mips?4/3:1);}
function canvas(p,size=128,map='albedo'){const c=document.createElement('canvas');c.width=c.height=size;const ctx=c.getContext('2d');ctx.putImageData(new ImageData(render(p,size,map),size,size),0,0);return c;}
const cache=new Map();function tile(recipe){if(!recipe)return null;const p=normalize(recipe),k=JSON.stringify(p);if(!cache.has(k)){if(cache.size>=24)cache.delete(cache.keys().next().value);cache.set(k,canvas(p,128));}return cache.get(k);}
function drawTile(ctx,recipe,x,y,w,h){if(!recipe)return false;try{ctx.drawImage(tile(recipe),x,y,w,h);return true;}catch(e){return false;}}

const tileKinds=['#','B','='];
function cellKey(x,y){if(!Number.isInteger(x)||!Number.isInteger(y)||x<0||y<0)throw Error('Coordenadas inválidas');return x+':'+y;}
function setCell(f,x,y,recipe){const k=cellKey(x,y),ch=f?.mapa?.[y]?.[x];if(!tileKinds.includes(ch))throw Error('Selecione uma célula de chão, parede ou plataforma');const cells={...(f.texturasCells||{})};if(recipe===null)delete cells[k];else cells[k]={ch,recipe:normalize(recipe)};return cells;}
function resolveTile(f,ch,x,y){if(!tileKinds.includes(ch))return null;const q=f?.texturasCells?.[x+':'+y];return q?.ch===ch&&q.recipe?q.recipe:f?.texturasTiles?.[ch]||null;}

// R29: separate animated VFX, not a solid or measured volumetric simulation.
const fireTypes=['flame','ground','burst'];
function fireRecipe(input={}){
 const n=(k,d,a,b)=>Number.isFinite(input[k])?clamp(input[k],a,b):d;
 return {schema:'player.fire/1',type:fireTypes.includes(input.type)?input.type:'flame',level:Math.round(n('level',5,1,10)),seed:Math.round(n('seed',42,0,2147483647)),intensity:n('intensity',.8,.2,1),wind:n('wind',0,-.35,.35)};
}
function fireField(p,u,v,phase){
 const L=p.level,t=p.type==='burst'?clamp(phase):mod(phase,1),tau=2*Math.PI;
 // Low levels use spatial/temporal quantization, higher levels progressively resolve details.
 const resolution=[16,24,32,48,64,96,128,160,192,256][L-1];
 if(L<=3){u=(Math.floor(u*resolution)+.5)/resolution;v=(Math.floor(v*resolution)+.5)/resolution;}
 const y=1-v,osc=Math.sin(tau*t),adv=(y-2*t),s=p.seed;
 let density=0,heat=0,smoke=0;
 if(p.type==='burst'){
  // One-shot expansion and dissipation; both ends transparent, suitable for sprite playback.
  const x=u-.5,dy=v-.5,r=Math.hypot(x,dy),angle=Math.atan2(dy,x);
  const radius=.025+.39*t,thickness=.045+.095*(1-t),perturb=.018*Math.sin(9*angle+tau*t)+.012*Math.cos(13*angle-tau*t);
  const envelope=smooth(clamp(t/.13))*smooth(clamp((1-t)/.28));
  const ring=1-smooth(clamp(Math.abs(r-radius-perturb)/thickness));
  const center=(1-smooth(clamp(r/(radius+.02))))*(1-smooth(clamp((t-.15)/.45)));
  density=envelope*clamp(Math.max(ring,center));heat=clamp(.35+.65*center+.3*ring);
 }else{
  const ground=p.type==='ground',x=u-.5-p.wind*y;
  const centers=ground?[-.30,-.15,0,.15,.30]:[-.12,0,.12];
  for(let i=0;i<centers.length;i++){
   const f=1+.15*Math.sin(tau*(t+i*.23)),h=(ground?.43:.82)*f*(.73+.27*hash(i,1,s));
   const yn=y/h,base=ground?.12:.15;
   const bend=(.045+.04*L/10)*yn*Math.sin(tau*(2*y-t+i*.29));
   const turbulence=(noise(mod(u,1),mod(adv,1),8,s+i+203)-.5)*.10*yn*(L/10);
   const width=base*Math.pow(Math.max(0,1-yn),.65);
   const d=1-smooth(clamp(Math.abs(x-centers[i]-bend-turbulence)/Math.max(.001,width)));
   const vertical=smooth(clamp(y/.045))*smooth(clamp((1-yn)/.20));
   const a=d*vertical;density=Math.max(density,a);
   heat=Math.max(heat,a*(.35+.65*(1-clamp(yn))));
  }
  const f=noise(mod(u,1),mod(adv,1),24,s+207);
  density*=.78+.22*f;heat=clamp(heat+.17*f*density);
  const plume=Math.max(0,1-Math.abs(x-.03*osc)/(.15+.2*y))*smooth(clamp((y-.28)/.25))*smooth(clamp((.98-y)/.22));
  smoke=plume*noise(mod(u,1),mod(adv,1),10,s+209)*.38*smooth((L-1)/9);
 }
 const fade=smooth(clamp(u/.035))*smooth(clamp((1-u)/.035))*smooth(clamp(v/.025))*smooth(clamp((1-v)/.025));
 density=clamp(density*fade*p.intensity);smoke=clamp(smoke*fade*p.intensity*(1-density));
 if(L<=3){density=Math.round(density*4)/4;heat=Math.round(heat*4)/4;smoke=Math.round(smoke*4)/4;}
 const color=heat<.5?[1,mix(.12,.48,heat*2),.025]:[1,mix(.48,1,(heat-.5)*2),mix(.025,.72,(heat-.5)*2)];
 const alpha=clamp(density+smoke),rgb=alpha?color.map((c,i)=>(c*density+[.24,.21,.19][i]*smoke)/alpha):[0,0,0];
 return {color:rgb,alpha,emission:clamp(density*(.4+.6*heat)),smoke};
}
function fireFrame(input,size=128,phase=0,map='rgba'){
 if(![32,64,128,256].includes(size)||!Number.isFinite(phase)||!['rgba','emission','smoke'].includes(map))throw Error('Quadro de fogo inválido');
 const p=fireRecipe(input),out=new Uint8ClampedArray(size*size*4);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
  const s=fireField(p,(x+.5)/size,(y+.5)/size,phase);
  const c=map==='rgba'?[...s.color,s.alpha]:[s[map],s[map],s[map],1];out.set(c.map(v=>Math.round(255*clamp(v))),(y*size+x)*4);
 }
 return out;
}
function fireSheet(input,size=128,count=8,map='rgba'){
 if(!Number.isInteger(count)||count<2||count>32)throw Error('Quantidade de quadros inválida');
 const p=fireRecipe(input),cols=Math.min(4,count),rows=Math.ceil(count/cols),width=cols*size,height=rows*size,data=new Uint8ClampedArray(width*height*4);
 for(let i=0;i<count;i++){
  const frame=fireFrame(p,size,p.type==='burst'?i/(count-1):i/count,map);
  for(let y=0;y<size;y++)data.set(frame.subarray(y*size*4,(y+1)*size*4),((Math.floor(i/cols)*size+y)*width+i%cols*size)*4);
 }
 return {width,height,cols,rows,count,data};
}

 // R33: portable, offline ZIP (stored entries, standard CRC-32; no external dependencies).
const crcTable=Uint32Array.from({length:256},(_,i)=>{let c=i;for(let j=0;j<8;j++)c=(c&1)?(0xedb88320^(c>>>1)):(c>>>1);return c>>>0;});
function crc32(bytes){let c=0xffffffff;for(const b of bytes)c=crcTable[(c^b)&255]^(c>>>8);return (c^0xffffffff)>>>0;}
function zipStore(entries){
 if(!Array.isArray(entries)||!entries.length||entries.length>64)throw Error('Pacote inválido');
 const seen=new Set(),records=[];let total=0,central=0;
 for(const e of entries){
  if(!e||typeof e.name!=='string'||!/^([a-zA-Z0-9_-]+\/)*[a-zA-Z0-9_-]+\.[a-zA-Z0-9]+$/.test(e.name)||e.name.length>160||seen.has(e.name)||!(e.data instanceof Uint8Array))throw Error('Entrada ZIP inválida');
  seen.add(e.name);const name=Uint8Array.from(e.name,c=>c.charCodeAt(0)),len=e.data.length;
  if(total+len+central>128*1024*1024)throw Error('Pacote excede 128 MiB');
  records.push({name,data:e.data,len,crc:crc32(e.data),offset:total});total+=30+name.length+len;central+=46+name.length;
 }
 const out=new Uint8Array(total+central+22),v=new DataView(out.buffer);
 const w=(i,n)=>v.setUint16(i,n,true),d=(i,n)=>v.setUint32(i,n,true);
 let c=total;
 for(const e of records){let p=e.offset;d(p,0x04034b50);w(p+4,20);w(p+12,33);d(p+14,e.crc);d(p+18,e.len);d(p+22,e.len);w(p+26,e.name.length);out.set(e.name,p+30);out.set(e.data,p+30+e.name.length);
  d(c,0x02014b50);w(c+4,20);w(c+6,20);w(c+14,33);d(c+16,e.crc);d(c+20,e.len);d(c+24,e.len);w(c+28,e.name.length);d(c+42,p);out.set(e.name,c+46);c+=46+e.name.length;
 }
 d(c,0x06054b50);w(c+8,records.length);w(c+10,records.length);d(c+12,central);d(c+16,total);return out;
}
function packageManifest(input,size){
 if(![64,128,256,512,1024].includes(size))throw Error('Pacote: resolução entre 64 e 1024 px');
 const p=normalize(input),maps=mapsFor(p);
 return {schema:'player.material-package/1',level:p.level,width:size,height:size,recipe:'recipe.json',maps:maps.map(id=>({id,file:'maps/'+id+'.png',colorSpace:id==='albedo'?'sRGB':'linear',origin:id==='albedo'&&p.reference?'reference_blend':'procedural_or_recipe'})),source:p.voxel?{id:p.voxel.id,reference:p.voxel.source,license:p.voxel.license,voxelSource:voxelCatalog.find(v=>v.id===p.voxel.id).source,voxelLicense:'CC0-1.0'}:null,normalConvention:'tangent space +Y',certified:false,notes:'PNG maps are static; optical and height maps are procedural approximations, not measured scans.'};
}
function importRecipe(value){
 if(!value||typeof value!=='object'||Array.isArray(value)||![1,2].includes(value.schema)||!allKinds.includes(value.kind)||!Number.isInteger(value.level)||value.level<1||value.level>10)throw Error('Receita PLAYER inválida');
 if(value.voxel!=null&&!validVoxel(value.voxel))throw Error('Âncora voxel inválida');
 if(value.reference!=null&&!validReference(value.reference))throw Error('Referência inválida');
 if(value.strokes!=null&&(!Array.isArray(value.strokes)||value.strokes.length>128||value.strokes.some(x=>!normalizeBrush(x))))throw Error('Marcas inválidas');
 return normalize(value);
}


 // R34: read only the bounded, uncompressed ZIP format emitted by PLAYER.
function unzipStored(bytes){
 if(!(bytes instanceof Uint8Array)||bytes.length<22||bytes.length>128*1024*1024)throw Error('ZIP inválido ou excede limite');
 const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),w=i=>v.getUint16(i,true),d=i=>v.getUint32(i,true),end=bytes.length-22;
 if(d(end)!==0x06054b50||w(end+4)||w(end+6)||w(end+20)||w(end+8)!==w(end+10))throw Error('ZIP não suportado');
 const count=w(end+10),start=d(end+16);if(!count||count>64||start+d(end+12)!==end)throw Error('Diretório ZIP inválido');
 const files=new Map();let c=start,expected=0;
 for(let i=0;i<count;i++){
  if(c+46>end||d(c)!==0x02014b50||w(c+8)||w(c+10)||w(c+30)||w(c+32)||w(c+34))throw Error('Entrada ZIP não suportada');
  const n=w(c+28),len=d(c+24),crc=d(c+16),p=d(c+42);
  if(!n||n>160||c+46+n>end||len!==d(c+20)||p!==expected||p+30+n+len>start||d(p)!==0x04034b50||w(p+6)||w(p+8)||w(p+28)||w(p+26)!==n||d(p+14)!==crc||d(p+18)!==len||d(p+22)!==len)throw Error('Entrada ZIP inconsistente');
  const name=String.fromCharCode(...bytes.subarray(c+46,c+46+n));
  if(!/^([a-zA-Z0-9_-]+\/)*[a-zA-Z0-9_-]+\.[a-zA-Z0-9]+$/.test(name)||files.has(name)||name!==String.fromCharCode(...bytes.subarray(p+30,p+30+n)))throw Error('Nome ZIP inválido');
  const data=bytes.subarray(p+30+n,p+30+n+len);if(crc32(data)!==crc)throw Error('CRC ZIP divergente: '+name);
  files.set(name,data);expected=p+30+n+len;c+=46+n;
 }
 if(c!==end||expected!==start)throw Error('Diretório ZIP inconsistente');return files;
}
function readMaterialPackage(bytes,decode){
 if(typeof decode!=='function')throw Error('Decodificador UTF-8 obrigatório');
 const files=unzipStored(bytes),read=name=>{const b=files.get(name);if(!b||b.length>2*1024*1024)throw Error('JSON ausente ou excessivo: '+name);return JSON.parse(decode(b));};
 const manifest=read('manifest.json'),recipe=importRecipe(read('recipe.json'));
 if(!manifest||manifest.schema!=='player.material-package/1'||manifest.recipe!=='recipe.json'||manifest.width!==manifest.height||manifest.level!==recipe.level)throw Error('Manifesto incompatível');
 const expected=packageManifest(recipe,manifest.width);
 if(!Array.isArray(manifest.maps)||manifest.maps.length!==expected.maps.length||files.size!==expected.maps.length+2)throw Error('Conjunto de mapas divergente');
 for(let i=0;i<expected.maps.length;i++){
  const e=expected.maps[i],m=manifest.maps[i];if(!m||m.id!==e.id||m.file!==e.file||m.colorSpace!==e.colorSpace)throw Error('Mapa inesperado');
  const b=files.get(e.file);
  if(!b||b.length<33||b.length!==m.bytes||crc32(b).toString(16).padStart(8,'0')!==m.crc32)throw Error('Mapa corrompido: '+e.id);
  const d=new DataView(b.buffer,b.byteOffset,b.byteLength);
  if(d.getUint32(0)!==0x89504e47||d.getUint32(4)!==0x0d0a1a0a||d.getUint32(8)!==13||d.getUint32(12)!==0x49484452||d.getUint32(16)!==expected.width||d.getUint32(20)!==expected.height)throw Error('Cabeçalho PNG inválido: '+e.id);
 }
 // Provenance is derived from the normalized recipe, not trusted from arbitrary manifest fields.
 return {recipe,manifest:expected,mapCount:expected.maps.length};
}

const api={nativeSizes,renderRows,materialCatalog,legacyKinds,allKinds,unzipStored,readMaterialPackage,crc32,zipStore,packageManifest,importRecipe,referenceCatalog,bundledReference,solidKinds,supportedPhysicalKinds,solidFields,fireTypes,fireRecipe,fireFrame,fireSheet,physicalKinds,physicalFields,mapsFor,voxelCatalog,voxelRecipe,preview,previewCanvas,profiles,preset,mipmap,inspectProfile,brushes,stamp,strokePath,setCell,resolveTile,kinds,levels,normalize,noise,sample,available,render,estimate,canvas,drawTile};if(typeof module==='object'&&module.exports)module.exports=api;else G.PlayerTexture=api;
})(typeof globalThis!=='undefined'?globalThis:this);
