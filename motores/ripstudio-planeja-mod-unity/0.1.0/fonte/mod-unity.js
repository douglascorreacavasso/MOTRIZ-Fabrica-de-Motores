"use strict";
/* RIP · gerador de mods para jogos Unity (Mono) — primeira versão (21/12/2026, desafio do Doug).
   Entrada: o mapa de classes do jogo (core/dotnet-meta.js) + um pedido (mod.json) com os itens novos.
   O RIP DESCOBRE no mapa o padrão "catálogo de objetos construíveis":
     · banco estático   → classe com static Dictionary<int,X> e static List<X> (+ método static Load)
     · ficha do item     → campo de X cujo tipo tem id:int, preço:int, liberado:bool, ícone:Sprite, get_name()
     · categoria         → enum na ficha (Trap, Door...)
     · desbloqueio       → classe com List<X> "unlocked*" (+ List<int> "*IDs") e métodos Init/Load
     · menu de construir → classe com List<X> e método Start
   e gera um plugin BepInEx 5 + Harmony (C#), o projeto, o .bat de compilar/instalar, a AULA e o grafo.
   Nada do jogo é copiado: o mod clona objetos em tempo de execução, dentro do próprio jogo. */
function createModUnity(){
 const isList=(t,x)=>t==="List<"+x+">";
 function discover(map){
  if(!map||map.schema!=="rip-dotnet-classes/1")throw Error("Mapa de classes do RIP necessário (core/dotnet-meta.js)");
  const C=map.classes,by=n=>C.filter(c=>c.name===n&&!c.nested)[0]||C.filter(c=>c.name===n)[0];
  const found={};
  const fichaDe=Xc=>{
   for(const f of Xc.fields){
    const T=by(f.type);if(!T)continue;
    const g=n=>T.fields.find(x=>x.access==="public"&&!x.static&&n.test(x.name));
    const id=T.fields.find(x=>x.name==="id"&&x.type==="int"),price=g(/^(price|cost|preco)$/i),unl=g(/^unlocked$/i),icon=T.fields.find(x=>x.type==="Sprite"&&/icon/i.test(x.name));
    const enm=T.fields.find(x=>{const e=by(x.type);return e&&e.extends==="Enum";});
    if(id&&price&&unl&&icon&&T.methods.some(m=>m.name==="get_name"))
     return {campo:f.name,classe:T.name,id:"id",preco:price.name,liberado:unl.name,icone:icon.name,
      categoria:enm?enm.name:null,categorias:enm?by(enm.type).fields.filter(x=>x.static).map(x=>x.name):[],
      dlc:(T.fields.find(x=>/unlockedByDLC/i.test(x.name))||{}).name||null,
      descricao:T.methods.some(m=>m.name==="get_description")};
   }
   return null;
  };
  const candidatos=[];
  for(const c of C){
   const dict=c.fields.find(f=>f.static&&f.access==="public"&&/^Dictionary<int,(\w+)>$/.test(f.type));
   if(!dict)continue;
   const X=/^Dictionary<int,(\w+)>$/.exec(dict.type)[1];
   const lists=c.fields.filter(f=>f.static&&f.access==="public"&&isList(f.type,X));
   const load=c.methods.find(m=>m.static&&m.access==="public"&&m.name==="Load"&&!m.params.length);
   const Xc=by(X);
   if(!lists.length||!load||!Xc)continue;
   const ficha=fichaDe(Xc);
   candidatos.push({classe:c.name,item:X,ficha:!!ficha});
   if(ficha&&!found.registro){const principal=(lists.find(l=>/^(all|tudo|todos|items|lista)$/i.test(l.name))||lists[0]).name;found.registro={classe:c.name,item:X,byId:dict.name,principal,listas:lists.map(l=>l.name),load:load.name};found.ficha=ficha;}
  }
  found.candidatos=candidatos;
  if(!found.registro)throw Error("Não achei banco de itens construíveis (Dictionary<int,X> + List<X> + Load() com ficha de preço/ícone). Candidatos: "+candidatos.map(c=>c.classe+"→"+c.item).join(", "));
  const X=found.registro.item;
  if(!found.ficha)throw Error("Não achei a ficha do item (id, preço, liberado, ícone, get_name) em "+X);
  for(const c of C){
   const l=c.fields.find(f=>f.access==="public"&&!f.static&&isList(f.type,X)&&/unlocked/i.test(f.name));
   if(!l)continue;
   const ids=c.fields.find(f=>f.access==="public"&&f.type==="List<int>"&&/unlocked.*ids?$/i.test(f.name));
   const hooks=c.methods.filter(m=>!m.static&&/^(Init|Load|CheckUnlocked\w*)$/.test(m.name)).map(m=>m.name);
   found.desbloqueio={classe:c.name,lista:l.name,ids:ids?ids.name:null,ganchos:[...new Set(hooks)]};break;
  }
  for(const c of C){
   const l=c.fields.find(f=>!f.static&&isList(f.type,X)&&/all/i.test(f.name));
   /* só classe de MENU (nunca a lista dos objetos já construídos no mapa, ex. DungeonObjects.all) */
   if(l&&/menu|build|shop|store|catalog/i.test(c.name)&&c.methods.some(m=>m.name==="Start")&&c.name!==found.registro.classe){found.menu={classe:c.name,lista:l.name,acesso:l.access};break;}
  }
  Object.defineProperty(found,"_by",{value:by,enumerable:false});
  found.subtipos=C.filter(c=>c.extends===X).map(c=>({classe:c.name,enums:c.fields.filter(f=>{const e=by(f.type);return e&&e.extends==="Enum"&&!f.static;}).map(f=>({campo:f.name,tipo:f.type,valores:by(f.type).fields.filter(x=>x.static).map(x=>x.name)})),flags:c.fields.filter(f=>f.type==="bool"&&f.access==="public").map(f=>f.name)}));
  return found;
 }

 const cs=s=>'"'+String(s).replace(/\\/g,"\\\\").replace(/"/g,'\\"')+'"';
 function validar(spec,d){
  if(!spec||!Array.isArray(spec.itens)||!spec.itens.length||spec.itens.length>20)throw Error("mod.json: lista de itens (1 a 20) necessária");
  const by=n=>d._by(n);
  const ids=new Set();
  for(const it of spec.itens){
   if(!Number.isSafeInteger(it.id)||it.id<10000||it.id>2000000000)throw Error("id do item deve ser inteiro ≥ 10000 (longe dos ids do jogo)");
   if(ids.has(it.id))throw Error("id repetido: "+it.id);ids.add(it.id);
   if(!/^[\w .,'À-ÿ()!-]{1,40}$/.test(it.nome||""))throw Error("nome inválido: "+it.nome);
   if(!Number.isSafeInteger(it.preco)||it.preco<0||it.preco>1e7)throw Error("preço inválido em "+it.nome);
   if(!/^[\w.-]+\.png$/i.test(it.icone||""))throw Error("ícone deve ser .png simples: "+it.icone);
   if(d.ficha.categorias.length&&!d.ficha.categorias.includes(it.categoria))throw Error("categoria "+it.categoria+" não existe no jogo ("+d.ficha.categorias.join(", ")+")");
   const sub=d.subtipos.find(s=>s.classe===it.base.tipo);
   if(!sub&&it.base.tipo!==d.registro.item)throw Error("tipo-base "+it.base.tipo+" não herda de "+d.registro.item);
   if(it.base.campo){const e=sub&&sub.enums.find(x=>x.campo===it.base.campo);if(!e||!e.valores.includes(it.base.valor))throw Error("campo/valor-base inválido: "+it.base.campo+"="+it.base.valor);}
   for(const fl of it.base.excluirSeVerdadeiro||[])if(!sub||!sub.flags.includes(fl))throw Error("campo "+fl+" não existe em "+it.base.tipo);
   if(!["caveira-tochas","caveira-boca","carta-porta","nenhum"].includes(it.visual||"nenhum"))throw Error("visual desconhecido: "+it.visual);
   if(it.visual==="caveira-boca"&&!/^[\w.-]+\.png$/i.test(it.mundoAberta||""))throw Error("caveira-boca precisa de mundoAberta (.png da boca aberta)");
   if(it.visual==="carta-porta"){const pt=by(it.base.tipo);if(!pt||!pt.fields.some(f=>f.name==="open"&&f.type==="bool"))throw Error("carta-porta precisa de tipo-base com campo open:bool");}
   const cp=it.comportamento;
   if(cp){
    if(cp.tipo!=="morder-se-demorar")throw Error("comportamento desconhecido: "+cp.tipo);
    for(const k of ["tempoLimite","recarga","multiplicadorDano"])if(typeof cp[k]!=="number"||!(cp[k]>0)||cp[k]>100)throw Error("comportamento."+k+" deve ser número entre 0 e 100");
    const alvo=cp.alvo||{};
    const chain=n=>{const out=[];let c=by(n);while(c&&out.length<12){out.push(c);c=by(c.extends);}return out;};
    const ch=chain(alvo.classe);
    if(!ch.length)throw Error("classe-alvo "+alvo.classe+" não existe no jogo");
    if(!ch.some(c=>c.methods.some(m=>m.name==="TakeDamage"&&m.access==="public"&&m.params.length===3&&m.params[0]==="float")))throw Error("classe-alvo "+alvo.classe+" sem TakeDamage(float,Entity,bool) público");
    if(!/^[\w-]{1,30}$/.test(alvo.tag||""))throw Error("tag do alvo inválida");
    const bt=by(it.base.tipo);if(!bt||!bt.methods.some(m=>m.name==="OnTriggerEnter"))throw Error("tipo-base sem OnTriggerEnter para desligar o disparo original");
    if(!bt.fields.some(f=>f.name==="damage"&&f.type==="int"&&f.access==="public"))throw Error("tipo-base sem campo público damage:int para calcular a mordida");
   }
  }
  if(!/^[a-z0-9-]{3,40}$/.test(spec.slug||""))throw Error("slug inválido");
 }

 function gerar(map,spec,opts={}){
  const d=discover(map);validar(spec,d);
  const R=d.registro,F=d.ficha,U=d.desbloqueio,M=d.menu,X=R.item;
  const itens=spec.itens.map(it=>"new ItemNovo{Id="+it.id+",Nome="+cs(it.nome)+",Descricao="+cs(it.descricao||"")+",Preco="+it.preco+",Icone="+cs(it.icone)+",Mundo="+cs(it.mundo||it.icone)+",Visual="+cs(it.visual||"nenhum")+",Categoria="+cs(it.categoria)+",BaseTipo="+cs(it.base.tipo)+",BaseCampo="+cs(it.base.campo||"")+",BaseValor="+cs(it.base.valor||"")+",Excluir=new string[]{"+(it.base.excluirSeVerdadeiro||[]).map(cs).join(",")+"},MundoAberta="+cs(it.mundoAberta||"")+",Comportamento="+cs(it.comportamento?it.comportamento.tipo:"")+(it.comportamento?",TempoLimite="+it.comportamento.tempoLimite+"f,Recarga="+it.comportamento.recarga+"f,MultDano="+it.comportamento.multiplicadorDano+"f,Tag="+cs(it.comportamento.alvo.tag):"")+"}").join(",\n   ");
  const comport=spec.itens.filter(i=>i.comportamento);
  const alvoClasse=comport.length?comport[0].comportamento.alvo.classe:null;
  const basesComport=[...new Set(comport.map(i=>i.base.tipo))];
  const adds=R.listas.filter(l=>l!==R.principal).map(l=>"if(!"+R.classe+"."+l+".Contains(g)) "+R.classe+"."+l+".Add(g);").join(" ");
  const unlockHooks=U?U.ganchos.map((h,i)=>`[HarmonyPatch(typeof(${U.classe}),${cs(h)})] static class P_Libera${i}{ static void Postfix(${U.classe} __instance){ Itens.Liberar(__instance); } }`).join("\n"):"";
  const code=`// Gerado pelo RIP (core/mod-unity.js) em ${opts.data||"?"} a partir do mapa de classes do jogo.
// Não edite à mão: edite mod.json e gere de novo pelo RIP. Pedido: ${spec.titulo}
using System; using System.Collections.Generic; using System.IO; using System.Linq;
using BepInEx; using BepInEx.Logging; using HarmonyLib; using UnityEngine;

namespace RipMod {
${R.classe==="GridObjects"&&X==="GridObject"&&F.classe==="Info"?"using GridObjects = Pooling.GridObjects;\nusing Info = GridObject.Info;":""}
[BepInPlugin(${cs("rip.mod."+spec.slug)}, ${cs(spec.titulo)}, ${cs(spec.versao||"1.0.0")})]
public class Plugin : BaseUnityPlugin {
 internal static ManualLogSource Log; internal static string Pasta;
 void Awake(){ Log=Logger; Pasta=Path.GetDirectoryName(Info.Location); new Harmony(${cs("rip.mod."+spec.slug)}).PatchAll(); Log.LogInfo("RIP: mod carregado com "+Itens.Lista.Length+" itens novos"); }
}
public class ItemNovo { public int Id, Preco; public string Nome, Descricao, Icone, Mundo, MundoAberta, Visual, Categoria, BaseTipo, BaseCampo, BaseValor, Comportamento, Tag; public string[] Excluir; public float TempoLimite, Recarga, MultDano; }

public static class Itens {
 public static readonly ItemNovo[] Lista = new ItemNovo[]{
   ${itens}
 };
 public static readonly Dictionary<int,ItemNovo> PorId = new Dictionary<int,ItemNovo>();
 public static readonly List<${X}> Criados = new List<${X}>();
 static GameObject guarda;
 public static Texture2D Textura(string arq){
  var p=Path.Combine(Plugin.Pasta,arq);
  if(!File.Exists(p)){ Plugin.Log.LogWarning("RIP: imagem ausente "+p); return null; }
  var t=new Texture2D(2,2,TextureFormat.RGBA32,false); ImageConversion.LoadImage(t,File.ReadAllBytes(p));
  t.filterMode=FilterMode.Point; t.wrapMode=TextureWrapMode.Clamp; return t;
 }
 static ${X} Base(ItemNovo it){
  foreach(var g in ${R.classe}.${R.principal}){
   if(g==null||g.${F.campo}==null||PorId.ContainsKey(g.${F.campo}.id)) continue;
   if(g.GetType().Name!=it.BaseTipo) continue;
   ${F.categoria?`if(g.${F.campo}.${F.categoria}.ToString()!=it.Categoria) continue;`:""}
   var tr=Traverse.Create(g);
   if(it.BaseCampo.Length>0){ var v=tr.Field(it.BaseCampo).GetValue(); if(v==null||v.ToString()!=it.BaseValor) continue; }
   if(it.Excluir.Any(c=>tr.Field(c).GetValue() is bool b && b)) continue;
   return g;
  }
  return null;
 }
 public static void Registrar(){
  if(Criados.Count>0||${R.classe}.${R.principal}==null||${R.classe}.${R.principal}.Count==0) return;
  if(${R.classe}.${R.byId}==null) return;
  var ids=new HashSet<int>();
  foreach(var item in Lista){
   if(!ids.Add(item.Id)||${R.classe}.${R.byId}.ContainsKey(item.Id)||${R.classe}.${R.principal}.Any(existing=>existing!=null&&existing.${F.campo}!=null&&existing.${F.campo}.id==item.Id)){
    Plugin.Log.LogError("RIP: conflito no ID "+item.Id+". Nenhum item adicionado.");
    return;
   }
  }
  guarda=new GameObject("RIP_ItensNovos"); guarda.SetActive(false); UnityEngine.Object.DontDestroyOnLoad(guarda);
  foreach(var it in Lista){
   var b=Base(it);
   if(b==null){ Plugin.Log.LogError("RIP: não achei objeto-base "+it.BaseTipo+" para "+it.Nome); continue; }
   var go=UnityEngine.Object.Instantiate(b.gameObject,guarda.transform); go.name="RIP_"+it.Id;
   var g=go.GetComponent<${X}>();
   if(g==null||g.${F.campo}==null||object.ReferenceEquals(g.${F.campo},b.${F.campo})){
    UnityEngine.Object.Destroy(go);
    Plugin.Log.LogError("RIP: dados não isolados para "+it.Nome);
    continue;
   }
   g.${F.campo}.id=it.Id; g.${F.campo}.${F.preco}=it.Preco; g.${F.campo}.${F.liberado}=true;${F.dlc?` g.${F.campo}.${F.dlc}=null;`:""}
   var tx=Textura(it.Icone); if(tx!=null) g.${F.campo}.${F.icone}=Sprite.Create(tx,new Rect(0,0,tx.width,tx.height),new Vector2(0.5f,0.5f),tx.width);
   try{ Visuais.Aplicar(go,it); }catch(Exception e){ Plugin.Log.LogWarning("RIP: visual de "+it.Nome+" falhou: "+e.Message); }
   ${R.classe}.${R.principal}.Add(g); ${adds} ${R.classe}.${R.byId}.Add(it.Id,g); Criados.Add(g); PorId.Add(it.Id,it);
   Plugin.Log.LogInfo("RIP: criado "+it.Nome+" (id "+it.Id+", preço "+it.Preco+") a partir de "+b.name);
  }
 }
 ${U?`public static void Liberar(${U.classe} p){
  Registrar(); if(p==null||p.${U.lista}==null) return;
  foreach(var g in Criados){ if(!p.${U.lista}.Contains(g)) p.${U.lista}.Add(g);${U.ids?` if(p.${U.ids}!=null&&!p.${U.ids}.Contains(g.${F.campo}.id)) p.${U.ids}.Add(g.${F.campo}.id);`:""} }
 }`:""}
}

[HarmonyPatch(typeof(${R.classe}),${cs(R.load)})] static class P_Banco{ static void Postfix(){ Itens.Registrar(); } }
[HarmonyPatch(typeof(${F.classe}),"get_name")] static class P_Nome{ static void Postfix(${F.classe} __instance, ref string __result){ ItemNovo it; if(__instance!=null&&Itens.PorId.TryGetValue(__instance.id,out it)) __result=it.Nome; } }
${F.descricao?`[HarmonyPatch(typeof(${F.classe}),"get_description")] static class P_Desc{ static void Postfix(${F.classe} __instance, ref string __result){ ItemNovo it; if(__instance!=null&&Itens.PorId.TryGetValue(__instance.id,out it)) __result=it.Descricao; } }`:""}
${unlockHooks}
${basesComport.map((b,i)=>`/* itens com comportamento próprio: o disparo original (${b}.OnTriggerEnter) não roda para eles */
[HarmonyPatch(typeof(${b}),"OnTriggerEnter")] static class P_Disparo${i}{ static bool Prefix(${b} __instance){ ItemNovo it; return !(__instance!=null&&__instance.${F.campo}!=null&&Itens.PorId.TryGetValue(__instance.${F.campo}.id,out it)&&it.Comportamento.Length>0); } }`).join("\n")}
${M?`[HarmonyPatch(typeof(${M.classe}),"Start")] static class P_Menu{ static void Postfix(${M.classe} __instance){ Itens.Registrar(); var l=Traverse.Create(__instance).Field(${cs(M.lista)}).GetValue<List<${X}>>(); if(l==null) return; bool mudou=false; foreach(var g in Itens.Criados) if(!l.Contains(g)){ l.Add(g); mudou=true; } if(mudou) Plugin.Log.LogInfo("RIP: itens novos no menu de construir"); } }`:""}

/* Visual no mundo: placa pixel art feita com o MATERIAL do próprio objeto (shader do jogo, sem tela rosa). */
public static class Visuais {
 public static void Aplicar(GameObject go, ItemNovo it){
  if(it.Visual=="nenhum") return;
  var tx=Itens.Textura(it.Mundo); if(tx==null) return;
  var rend=go.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r=>r.sharedMaterial!=null);
  var b=Limites(go);
  var placa=Placa(go,rend,tx,"RIP_Placa");
  float lado=Mathf.Max(b.size.x,b.size.z,0.6f);
  if(it.Visual=="caveira-tochas"){
   placa.transform.localScale=Vector3.one*lado*1.6f;
   placa.transform.localPosition=new Vector3(b.center.x,b.max.y+lado*0.8f,b.center.z);
   placa.AddComponent<Olhar>();
   foreach(var lx in new[]{-0.55f,0.55f}){
    var l=new GameObject("RIP_Tocha"); l.transform.SetParent(placa.transform,false); l.transform.localPosition=new Vector3(lx,0.1f,-0.1f);
    var luz=l.AddComponent<Light>(); luz.type=LightType.Point; luz.color=new Color(1f,0.55f,0.15f); luz.range=lado*3f; luz.intensity=2.2f;
    l.AddComponent<Chama>().luz=luz;
   }
  } else if(it.Visual=="caveira-boca"){
   placa.transform.localScale=Vector3.one*lado*1.8f;
   placa.transform.localPosition=new Vector3(b.center.x,b.max.y+lado*0.9f,b.center.z);
   var olhar=placa.AddComponent<Olhar>();
   var luzes=new List<Light>();
   foreach(var lx in new[]{-0.2f,0.2f}){
    var l=new GameObject("RIP_OlhoEmChamas"); l.transform.SetParent(placa.transform,false); l.transform.localPosition=new Vector3(lx,0.1f,-0.15f);
    var luz=l.AddComponent<Light>(); luz.type=LightType.Point; luz.color=new Color(1f,0.42f,0.06f); luz.range=lado*2.5f; luz.intensity=2.5f;
    l.AddComponent<Chama>().luz=luz; luzes.Add(luz);
   }
   ${alvoClasse?`if(it.Comportamento=="morder-se-demorar"){
    var m=go.AddComponent<Mandibula>();
    m.tempoLimite=it.TempoLimite; m.recarga=it.Recarga; m.tagAlvo=it.Tag; m.placa=placa.transform; m.olhar=olhar; m.olhos=luzes.ToArray();
    m.mat=placa.GetComponent<MeshRenderer>().sharedMaterial; m.fechada=tx; m.aberta=Itens.Textura(it.MundoAberta);
    var basico=go.GetComponent<${spec.itens.find(i=>i.comportamento).base.tipo}>(); m.dano=(basico!=null?basico.damage:10)*it.MultDano;
   }`:""}
  } else if(it.Visual=="carta-porta"){
   float alt=Mathf.Max(b.size.y,1f);
   placa.transform.localScale=new Vector3(alt*0.42f,alt*0.6f,1f);
   placa.transform.localPosition=new Vector3(b.center.x,b.center.y,b.min.z-0.02f);
   var tras=Placa(go,rend,tx,"RIP_PlacaTras"); tras.transform.localScale=placa.transform.localScale;
   tras.transform.localPosition=new Vector3(b.center.x,b.center.y,b.max.z+0.02f); tras.transform.localRotation=Quaternion.Euler(0,180,0);
   var gira=go.AddComponent<CartaGira>(); gira.cartas=new[]{placa.transform,tras.transform}; gira.tipoPorta=it.BaseTipo;
  }
 }
 static GameObject Placa(GameObject pai, Renderer modelo, Texture2D tx, string nome){
  var q=GameObject.CreatePrimitive(PrimitiveType.Quad); q.name=nome; q.layer=pai.layer;
  var col=q.GetComponent<Collider>(); if(col!=null) UnityEngine.Object.DestroyImmediate(col);
  q.transform.SetParent(pai.transform,false);
  var r=q.GetComponent<MeshRenderer>();
  var mat=modelo!=null?new Material(modelo.sharedMaterial):r.sharedMaterial;
  if(mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap",tx);
  if(mat.HasProperty("_MainTex")) mat.SetTexture("_MainTex",tx);
  if(mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor",Color.white);
  if(mat.HasProperty("_Color")) mat.SetColor("_Color",Color.white);
  if(mat.HasProperty("_EmissionColor")){ mat.EnableKeyword("_EMISSION"); mat.SetTexture("_EmissionMap",tx); mat.SetColor("_EmissionColor",new Color(0.35f,0.35f,0.35f)); }
  if(mat.HasProperty("_Cutoff")){ mat.SetFloat("_AlphaClip",1f); mat.SetFloat("_Cutoff",0.5f); mat.EnableKeyword("_ALPHATEST_ON"); }
  r.sharedMaterial=mat; r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
  return q;
 }
 static Bounds Limites(GameObject go){
  var inv=go.transform.worldToLocalMatrix; bool tem=false; var bb=new Bounds(Vector3.zero,Vector3.one);
  foreach(var mf in go.GetComponentsInChildren<MeshFilter>(true)){
   if(mf.sharedMesh==null||mf.name.StartsWith("RIP_")) continue;
   var m=inv*mf.transform.localToWorldMatrix; var lb=mf.sharedMesh.bounds;
   foreach(var s in new[]{-1,1}) foreach(var t in new[]{-1,1}) foreach(var u in new[]{-1,1}){
    var p=m.MultiplyPoint3x4(lb.center+Vector3.Scale(lb.extents,new Vector3(s,t,u)));
    if(!tem){ bb=new Bounds(p,Vector3.zero); tem=true; } else bb.Encapsulate(p);
   }
  }
  return bb;
 }
}
public class Olhar : MonoBehaviour { void LateUpdate(){ var c=Camera.main; if(c!=null) transform.rotation=Quaternion.LookRotation(transform.position-c.transform.position); } }
${alvoClasse?`/* Caveirona: abre a boca e encara quem chega; quem demora mais que tempoLimite leva a mordida (boca fecha + dano). */
public class Mandibula : MonoBehaviour {
 public float tempoLimite=2.5f, recarga=3f, dano=30f; public string tagAlvo="Hero";
 public Texture2D aberta, fechada; public Material mat; public Transform placa; public Olhar olhar; public Light[] olhos;
 readonly Dictionary<Collider,float> dentro=new Dictionary<Collider,float>();
 float pronto; bool aberto;
 bool Construida(){ var g=GetComponent<${X}>(); if(g==null) return false; var v=Traverse.Create(g).Property("isBuilt").GetValue(); return v is bool b && b; }
 void Start(){ var r=placa!=null?placa.GetComponent<MeshRenderer>():null; if(r!=null) mat=r.material; /* material próprio desta cópia */ Trocar(fechada); aberto=false; }
 void OnTriggerEnter(Collider c){ if(c==null||!c.CompareTag(tagAlvo)||!Construida()) return; if(!dentro.ContainsKey(c)) dentro[c]=Time.time; Abrir(); }
 void OnTriggerExit(Collider c){ if(c!=null) dentro.Remove(c); if(dentro.Count==0){ Fechar(); if(olhar!=null) olhar.enabled=true; } }
 void Update(){
  if(dentro.Count==0) return;
  foreach(var k in dentro.Keys.Where(k=>k==null||!k.gameObject.activeInHierarchy).ToList()) dentro.Remove(k);
  if(dentro.Count==0){ Fechar(); if(olhar!=null) olhar.enabled=true; return; }
  var alvo=dentro.Keys.First();
  if(placa!=null){ if(olhar!=null) olhar.enabled=false; var d=placa.position-alvo.transform.position; d.y=0; if(d.sqrMagnitude>0.001f) placa.rotation=Quaternion.Slerp(placa.rotation,Quaternion.LookRotation(d),Time.deltaTime*6f); }
  if(Time.time<pronto) return;
  var lentos=dentro.Where(kv=>Time.time-kv.Value>=tempoLimite).Select(kv=>kv.Key).ToList();
  if(lentos.Count==0){ Abrir(); return; }
  Fechar(); pronto=Time.time+recarga;
  foreach(var c in lentos){
   var h=c.GetComponentInParent<${alvoClasse}>();
   if(h!=null&&h.isAlive){ h.TakeDamage(dano,null,false); Plugin.Log.LogInfo("RIP: Caveirona mordeu "+h.name+" ("+dano+")"); }
   dentro[c]=Time.time+recarga;
  }
  foreach(var l in olhos) if(l!=null) l.intensity*=1.8f;
  StartCoroutine(Reabrir());
 }
 System.Collections.IEnumerator Reabrir(){ yield return new WaitForSeconds(0.7f); if(dentro.Count>0) Abrir(); }
 void Abrir(){ if(aberto) return; aberto=true; Trocar(aberta); }
 void Fechar(){ aberto=false; Trocar(fechada); }
 void Trocar(Texture2D t){ if(mat==null||t==null) return; foreach(var p in new[]{"_BaseMap","_MainTex","_EmissionMap"}) if(mat.HasProperty(p)) mat.SetTexture(p,t); }
}`:""}
/* Porta do Ás: quando a porta abre, a carta gira como carta virando na mesa. */
public class CartaGira : MonoBehaviour {
 public Transform[] cartas; public string tipoPorta, campoAberta="open"; float ang; Component porta;
 void Start(){ porta=GetComponent(tipoPorta); }
 void Update(){
  if(cartas==null||porta==null) return;
  var v=Traverse.Create(porta).Field(campoAberta).GetValue(); bool aberta=v is bool b && b;
  ang=Mathf.MoveTowards(ang,aberta?180f:0f,Time.deltaTime*360f);
  for(int i=0;i<cartas.Length;i++) if(cartas[i]!=null) cartas[i].localRotation=Quaternion.Euler(0,(i==0?0f:180f)+ang,0);
 }
}
public class Chama : MonoBehaviour { public Light luz; float b0; void Start(){ b0=luz!=null?luz.intensity:1f; } void Update(){ if(luz!=null) luz.intensity=b0*(0.7f+0.3f*Mathf.PerlinNoise(Time.time*7f,transform.position.x*3f)); } }
}
`;
  const managed=opts.managed||"$(Jogo)\\"+(opts.dataDir||"Jogo_Data")+"\\Managed";
  const refs=["Assembly-CSharp","UnityEngine","UnityEngine.CoreModule","UnityEngine.ImageConversionModule","UnityEngine.PhysicsModule"].map(n=>`  <Reference Include="${n}"><HintPath>${managed}\\${n}.dll</HintPath><Private>false</Private></Reference>`).concat(["BepInEx","0Harmony"].map(n=>`  <Reference Include="${n}"><HintPath>$(BepCore)\\${n}.dll</HintPath><Private>false</Private></Reference>`)).join("\n");
  const csproj=`<Project Sdk="Microsoft.NET.Sdk">
 <PropertyGroup>
  <TargetFramework>netstandard2.1</TargetFramework>
  <AssemblyName>RipMod.${spec.slug}</AssemblyName>
  <LangVersion>latest</LangVersion>
  <Nullable>disable</Nullable>
  <GenerateDocumentationFile>false</GenerateDocumentationFile>
  <Jogo>${opts.jogo||"C:\\Jogo"}</Jogo>
  <BepCore Condition="'$(BepCore)'==''">$(Jogo)\\BepInEx\\core</BepCore>
 </PropertyGroup>
 <ItemGroup>
${refs}
 </ItemGroup>
</Project>
`;
  const plug="%JOGO%\\BepInEx\\plugins\\RipMod."+spec.slug;
  const bat=`@echo off
rem Gerado pelo RIP: compila o mod e instala no jogo. Log em compilar.log.
setlocal
cd /d "%~dp0"
set "JOGO=${opts.jogo||"C:\\Jogo"}"
echo [RIP] %date% %time% > compilar.log
if not exist "%JOGO%\\BepInEx\\core\\BepInEx.dll" (echo [RIP] BepInEx nao instalado no jogo >> compilar.log & exit /b 2)
where dotnet >> compilar.log 2>&1 || (echo [RIP] dotnet nao encontrado >> compilar.log & exit /b 3)
dotnet build "RipMod.${spec.slug}.csproj" -c Release -o saida >> compilar.log 2>&1
if errorlevel 1 (echo [RIP] COMPILACAO FALHOU >> compilar.log & exit /b 1)
if not exist "${plug}" mkdir "${plug}"
copy /y "saida\\RipMod.${spec.slug}.dll" "${plug}\\" >> compilar.log
${[...new Set(spec.itens.flatMap(i=>[i.icone,i.mundo||i.icone,i.mundoAberta].filter(Boolean)))].map(f=>`copy /y "${f}" "${plug}\\" >> compilar.log`).join("\n")}
echo [RIP] OK: mod instalado em ${plug} >> compilar.log
exit /b 0
`;
  const passos=[
   "1 · O que o RIP leu: "+map.counts.types+" classes do jogo. Banco de itens: "+R.classe+" (static "+R.byId+" + listas "+R.listas.join(", ")+", carregado em "+R.classe+"."+R.load+"()).",
   "2 · Ficha de cada item: "+X+"."+F.campo+" ("+F.classe+"): id, "+F.preco+" (preço), "+F.liberado+" (liberado), "+F.icone+" (ícone)"+(F.categoria?", "+F.categoria+" ("+F.categorias.join("/")+")":"")+". Nome e descrição vêm de "+F.classe+".get_name()/get_description().",
   "3 · Desbloqueio: "+(U?U.classe+"."+U.lista+(U.ids?" + "+U.ids:"")+", recalculado em "+U.ganchos.join("/"):"não encontrado")+". Menu de construir: "+(M?M.classe+"."+M.lista:"não encontrado")+".",
   "4 · Técnica: BepInEx 5 carrega o plugin; Harmony coloca código DEPOIS (Postfix) de métodos do jogo sem alterar o arquivo do jogo. Desinstalar = apagar a pasta do plugin.",
   "5 · Como o item nasce: depois de "+R.classe+"."+R.load+"(), o mod clona um objeto-base ("+spec.itens.map(i=>i.base.tipo+(i.base.campo?" "+i.base.campo+"="+i.base.valor:"")).join("; ")+"), troca id, preço, liberado e ícone, e registra no banco (incluindo "+R.byId+", que o save usa para recarregar).",
   "6 · Nome e descrição: Postfix em get_name/get_description devolve o texto novo quando o id é de um item do mod.",
   "7 · Já disponível no início: Postfix em "+(U?U.ganchos.join("/"):"(sem desbloqueio)")+" coloca os itens na lista de liberados do jogador; o menu recebe os itens antes de montar os botões.",
   "8 · Visual e comportamento novos: placa pixel art com o MATERIAL do próprio objeto (mesmo shader do jogo, sem tela rosa) e luzes com chama tremulando (Perlin)."+(spec.itens.some(i=>i.comportamento)?" Caveirona: o disparo original ("+[...new Set(spec.itens.filter(i=>i.comportamento).map(i=>i.base.tipo))].join("/")+".OnTriggerEnter) é desligado só para ela (Prefix que devolve false); o componente Mandibula abre a boca quando um alvo com tag \""+spec.itens.find(i=>i.comportamento).comportamento.alvo.tag+"\" entra, vira para encará-lo e, se ele ficar mais de "+spec.itens.find(i=>i.comportamento).comportamento.tempoLimite+" s, fecha a boca e chama TakeDamage(dano, null, false) — a MESMA chamada que o IL da armadilha original usa — com dano = damage-base × "+spec.itens.find(i=>i.comportamento).comportamento.multiplicadorDano+"; recarga "+spec.itens.find(i=>i.comportamento).comportamento.recarga+" s.":"")+(spec.itens.some(i=>i.visual==="carta-porta")?" Porta do Ás: o componente CartaGira lê o campo open da porta e gira a carta 180° quando ela abre.":""),
   "9 · Cuidado: um save que usa itens do mod precisa do mod para carregar. Ids "+spec.itens.map(i=>i.id).join(", ")+" foram escolhidos longe dos ids do jogo.",
   "10 · Para mudar: edite mod.json (nome, preço, ícone, base) e peça ao RIP para gerar de novo; depois rode COMPILAR_E_INSTALAR.bat."
  ];
  const t=Number.isSafeInteger(opts.at)?opts.at:Date.now();
  const P="projeto:mod-"+spec.slug,A="aula:mod-"+spec.slug;
  const nodes=[{id:P,type:"projeto",label:("Mod · "+spec.titulo).slice(0,100),count:1,last:t},{id:A,type:"aula",label:("Como o RIP editou: "+spec.titulo).slice(0,100),count:1,last:t}];
  const edges=[{from:P,to:A,type:"ensina",count:1,last:t}];
  for(const [k,v] of [["banco",R.classe],["ficha",F.classe],["desbloqueio",U&&U.classe],["menu",M&&M.classe]])if(v){const id="tema:mod-"+spec.slug+"/"+k;nodes.push({id,type:"tema",label:(k+": "+v).slice(0,100),count:1,last:t});edges.push({from:A,to:id,type:"usa",count:1,last:t});}
  for(const it of spec.itens){const id="evidencia:mod-"+spec.slug+"/item-"+it.id;nodes.push({id,type:"evidencia",label:(it.nome+" · preço "+it.preco).slice(0,100),count:1,last:t});edges.push({from:P,to:id,type:"cria",count:1,last:t});}
  const grafo={schema:"rip-learning-graph/1",version:1,enabled:true,nodes,edges,events:[{id:"ev-mod-"+t.toString(36),kind:"evidence",at:t,nodes:[P,A],outcome:"mod gerado pelo RIP",source:"rip:mod-unity"}]};
  const verificar=`@echo off
rem Gerado pelo RIP: SÓ compila (não instala nada no jogo). Usa as DLLs do BepInEx da pasta lib ao lado. Log em verificar.log.
cd /d "%~dp0"
echo [RIP] %date% %time% > verificar.log
dotnet build "RipMod.${spec.slug}.csproj" -c Release -o saida-teste -p:BepCore="%~dp0lib" >> verificar.log 2>&1
if errorlevel 1 (echo [RIP] COMPILACAO FALHOU >> verificar.log & exit /b 1)
echo [RIP] COMPILOU OK >> verificar.log
`;
  return {descoberta:d,arquivos:{["Plugin.cs"]:code,["RipMod."+spec.slug+".csproj"]:csproj,["COMPILAR_E_INSTALAR.bat"]:bat.replace(/\n/g,"\r\n"),["VERIFICAR_COMPILACAO.bat"]:verificar.replace(/\n/g,"\r\n")},aula:{titulo:"Como o RIP editou "+spec.titulo,passos},grafo};
 }
 return {discover,gerar};
}
if(typeof module!=="undefined"&&module.exports)module.exports=createModUnity;else globalThis.RIPModUnity=createModUnity;

