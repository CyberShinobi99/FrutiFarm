#!/usr/bin/env python3
"""FrutiFarm: panel local para farmear clips en ComfyUI. http://127.0.0.1:8765"""
import json, os, re, threading, time, urllib.request, urllib.parse, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import farm

BASE = os.path.dirname(os.path.abspath(__file__))
STATE = {"jobs": [], "running": False, "log": [], "infinito": False, "historias": [], "semilla": 0}
try:
    STATE["jobs"] = json.load(open(os.path.join(BASE, "estado.json"), encoding="utf-8"))
except Exception:
    pass
def persistir():
    try: json.dump(STATE["jobs"], open(os.path.join(BASE, "estado.json"), "w", encoding="utf-8"), ensure_ascii=False)
    except Exception: pass

REGISTRO = os.path.join(BASE, "registro.json")
def cargar_registro():
    try: return json.load(open(REGISTRO, encoding="utf-8"))
    except Exception: return []
def guardar_registro(titulo, completa, capitulo=1):
    reg = cargar_registro()
    for r in reg:
        if r["titulo"] == titulo:
            r["capitulos"] = max(r.get("capitulos", 1), capitulo); break
    else:
        reg.append({"titulo": titulo, "completa": completa, "capitulos": capitulo})
    json.dump(reg, open(REGISTRO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def log(msg):
    STATE["log"].append(f"{time.strftime('%H:%M:%S')} {msg}")
    STATE["log"] = STATE["log"][-80:]

SEMILLAS=[
 ('El plato fuera de la mesa','Fresa limpia casas desde joven y con ese dinero paga la renta, la luz y hasta las fiestas de su familia.','Fresa limpia casas desde joven y con ese dinero paga la renta, la luz y hasta las fiestas de su familia. Pero su Mamá Sandía se avergüenza de su uniforme: en la cena de Navidad la deja fuera, con un plato desechable con su nombre escrito a mano. Su Hermana Uva, la favorita, se burla: «Ese plato es tu lugar». Fresa guarda el plato, deja de pagar y funda su propia empresa de limpieza. Años después la familia pierde la casa por deuda y Fresa la compra en silencio, a su nombre. En la primera cena en su casa pone el plato desechable viejo en el centro de la mesa. Silencio total. Al final les sirve en porcelana: «En esta casa todos se sientan. Pero nadie vuelve a humillar a nadie». El plato viejo queda enmarcado en la pared.'),
 ('Las 200 cartas que mamá escondió','Pera creció creyendo que su papá Mango la abandonó.','Pera creció creyendo que su papá Mango la abandonó. A los 30 años, limpiando el clóset de su Mamá Manzana, encuentra una caja con 200 sobres atados con hilo: cartas de su padre, una por cada cumpleaños, interceptadas durante décadas por orgullo tras el divorcio. La última dice: «Si algún día lees esto, nunca dejé de buscarte». Pera lo llama. Él contesta al segundo timbre. La pregunta que divide comentarios: ¿perdonas a una madre que te robó 24 años?'),
 ('La herencia vaciada por la hermana','Fresa y Frambuesa eran inseparables.','Fresa y Frambuesa eran inseparables. Sus padres les dieron el adelanto de herencia para comprar una casa juntas. Un día el banco llama a Fresa: la cuenta está vacía. Frambuesa había sacado todo para pagar sus deudas en silencio. La pérdida mayor no es el dinero, es la confianza. Meses después Frambuesa aparece con una caja de monedas y una libreta: «No vine a pedir perdón. Vine a devolverlo todo». ¿De dónde salió el dinero?'),
 ('Aliada con la otra','Piña descubre que su esposo Mango tiene otra: Maracuyá.','Piña descubre que su esposo Mango tiene otra: Maracuyá. En vez de pelear con ella, la busca. Descubren que a las dos les prometió la misma casa, con dos llaves iguales. Se alían, preparan las maletas de Mango y lo esperan juntas en la sala. Cuando él entra, sobre la mesa hay una tercera llave. ¿De quién es?'),
 ('Esperé a que terminara la casa','Piña supo del engaño el primer mes.','Piña supo del engaño el primer mes. No dijo nada. Aguantó dos años mientras Mango construía «la casa de sus sueños» con sus propias manos. El día que puso la última teja, ella presentó el divorcio. El juez le dejó la casa a ella. Mango llegó con su maleta a «su» casa y la cerradura ya había cambiado. ¿Paciencia inteligente o venganza fría?'),
 ('La amante en el velorio','En el velorio de Mango, entre las velas de luto, aparece Maracuyá con un sobre.','En el velorio de Mango, entre las velas de luto, aparece Maracuyá con un sobre. La familia quiere echarla, pero ella trae la copia del testamento: hay una cláusula sorpresa que nadie conocía y que cambia quién se queda con la casa. La viuda Piña tiene que decidir si la escucha frente a todos.'),
 ('La deuda inventada del abuelo','Plátano trabajó 12 años en el taller familiar pagando una deuda que, según su padre, el abuelo había dejado.','Plátano trabajó 12 años en el taller familiar pagando una deuda que, según su padre, el abuelo había dejado. Sin vacaciones, sin sueldo completo, «por la familia». Al morir el abuelo, el notario lee los papeles: la deuda nunca existió. Su padre la inventó para retenerlo. ¿Se queda con el taller o se va para siempre?'),
 ('Mi hermana era la amante','En el funeral de su esposo, Fresa descubre entre las flores una tarjeta firmada con la letra de su propia hermana Frambuesa: «Siempre fuiste mío».','En el funeral de su esposo, Fresa descubre entre las flores una tarjeta firmada con la letra de su propia hermana Frambuesa: «Siempre fuiste mío». Frente a toda la familia tiene que decidir si lo grita ahí mismo o espera a que bajen el ataúd.'),
 ('Fracasada en el brindis','En su cumpleaños la humillan frente a todos; ella trae en un sobre el testamento que la hace dueña de la casa.','En el brindis de su cumpleaños, Mamá Piña llama «fracasada» a su hija Limón frente a toda la familia. Limón sonríe, levanta su copa y saca un sobre sellado: el testamento del Abuelo Coco. La casa que la familia rentaba en secreto era suya desde hace años. «Brindo por los que viven en mi casa». ¿Los echa esa noche o les da 30 días?'),
 ('El padrino que era su padre','A los 18 descubre que su padrino era su padre; un caramelo por cumpleaños era su forma de quererla.','Cereza creció con un padrino que nunca faltó: cada cumpleaños, un caramelo envuelto en papel dorado. A los 18, su madre le entrega una lata con todos los envoltorios guardados y una carta: el padrino era su padre, que calló para no romper la familia. ¿Debió decirlo antes o la protegió callando?'),
 ('Robé la caja y papá cargó la culpa','Hijo roba la panadería familiar, el negocio quiebra y el padre acepta la culpa; lo supo desde el primer día.','Plátano robó dinero de la caja de la panadería de su Papá Mango a los 17. El negocio quebró y el padre cargó la culpa en silencio durante 10 años. Cuando Plátano por fin confiesa, Mango abre la libreta de cuentas: la cantidad estaba marcada desde el primer día. «Lo supe siempre. Esperaba que volvieras».'),
 ('El vecino que le dejó la casa','Hereda la casa de un vecino al que apenas saludaba; en un clóset, todas sus notitas atadas con hilo.','Limoncito apenas saludaba a su vecino Coco. Al morir, le deja su casa. En un clóset encuentra atadas con hilo todas las notitas que le dejó en la puerta durante años: eran su única conversación real. La última, sin abrir: «Para cuando dudes de ti».'),
 ('Mamá tiró las cosas de papá','Su madre vació su cuarto y tiró el reloj y la guitarra de su padre; el vecino rescató las cajas en secreto.','Kiwi vuelve de viaje y su Mamá Sandía vació su cuarto: reloj, cartas y guitarra de su padre fallecido, a la basura para hacer espacio al novio. El vecino Coco abre su garaje: «Yo no pude tirarlo». ¿Vuelve a esa casa o solo recoge la caja?'),
 ('La caja del hermano favorito','En el testamento, el hermano favorito recibe solo una cajita vacía con una nota del abuelo.','En la lectura del testamento, Plátano, el favorito, recibe solo una cajita vacía con una nota: el Abuelo Coco sabía que falsificó su firma para préstamos y que su hermana Uva los pagó en silencio. La nota dice: «Si lees esto, rompiste tu promesa».'),
 ('Guardé su anillo 31 años','Limpiadora encuentra un anillo grabado y lo guarda 31 años; su hija localiza a la dueña.','Papaya limpiaba un motel cuando encontró un anillo grabado. Lo guardó en una lata de café por necesidad y culpa, casi lo empeña dos veces. 31 años después su hija Fresa localiza a la dueña Pera, que no lo quiere de vuelta: se lo regala a la hija. ¿Robo o custodia del destino?'),
 ('Despedido a los 39, taller propio','Lo despiden a los 39, monta un tallercito y su exjefe termina siendo su cliente.','A Coco lo despidieron a los 39 y quedó roto. Montó un tallercito de muebles con su caja de herramientas y un primer taburete torcido. Un año después entra su exjefe Sandía a pedir un mueble urgente. ¿Acepta o cierra la puerta? ¿Le cobra el doble?'),
]
def stats():
    try:
        d=farm.req("/system_stats"); dev=(d.get("devices") or [{}])[0]; sysd=d.get("system",{})
        gb=lambda x: round(x/1e9,1) if x else None
        return {"vram_total":gb(dev.get("vram_total")),"vram_libre":gb(dev.get("vram_free")),
                "ram_total":gb(sysd.get("ram_total")),"ram_libre":gb(sysd.get("ram_free"))}
    except Exception:
        return {}
def historias():
    out=[{"titulo":t,"resumen":r,"completa":c,"fuente":"Banco FrutiFarm"} for t,r,c in SEMILLAS]
    import random as _r, html as _h
    for pagina in _r.sample(range(1,80),4):
        try:
            req=urllib.request.Request(f"https://www.tusecreto.me/?filter=viejos&page={pagina}",
                                       headers={"User-Agent":"Mozilla/5.0"})
            doc=urllib.request.urlopen(req,timeout=8).read().decode("utf-8","ignore")
            for t in re.findall(r'<p class="mb-4">([^<]{80,600})</p>',doc):
                texto=_h.unescape(t).strip()
                titulo=texto.split(".")[0][:70]
                out.append({"titulo":titulo+"…","resumen":texto[:220],"completa":texto,"fuente":"TuSecreto"})
        except Exception:
            pass
    vistos=set(); unicas=[]
    for h in out:
        if h["titulo"] not in vistos:
            vistos.add(h["titulo"]); unicas.append(h)
    return unicas
def comfy_alive():
    try:
        farm.req("/system_stats"); return True
    except Exception:
        return False

ESCENAS=[
 ("grand mansion hall, she storms toward camera, tracking backward, servants bow","¡Hoy todos van a saber la verdad!"),
 ("elegant dining room, she walks around the long table, camera arcs around her","¡Ese plato no es mi lugar!"),
 ("rainy mansion entrance at night, she pushes both doors open herself, wet steps","¡Ya no voy a callar más!"),
 ("marble staircase, she descends step by step toward camera, chandelier light","¡Mírenme bien, soy la dueña!"),
 ("luxury kitchen, she sets a plate down hard on the counter, close-up reaction","¡En esta casa todos se sientan!"),
 ("garden terrace at golden hour, she walks to the railing and turns to camera","¡Nadie vuelve a humillar a nadie!"),
]
def prompt_clip(n, frase):
    escena, linea = ESCENAS[(n-1) % len(ESCENAS)]
    return (f"<Picture 1> is the young strawberry protagonist in her red gala dress. "
      f"<Picture 2> shows the three fruit servants: old lemon butler, purple grape maid, grumpy orange doorman. "
      f"Keep every face exact, no humans, each servant appears only once. Vertical 9:16 cinematic 3D animation, warm light. "
      f"Story beat: {frase} Scene: {escena}. Strong parallax, real visible steps, face large at the end. "
      f"She stops close to camera and says in a young emotional female voice, clear Latin American Spanish, "
      f"slow intelligible pronunciation, exact lip sync: \"{linea}\" Single voice, no music while she speaks, no background voices.")
def loop_infinito():
    import time as _t
    while STATE["infinito"]:
        try:
            hs = historias()  # frescas de TuSecreto en cada vuelta, sin límite
            h = hs[STATE["semilla"] % len(hs)]; STATE["semilla"] += 1
            frases = [f.strip() for f in re.split(r"(?<=[.!?])\s+", h.get("completa", h["resumen"])) if len(f.strip()) > 20][:6] or [h["resumen"]]
            jobs = []
            for n, frase in enumerate(frases, 1):
                jobs.append({"name": f"INF{STATE['semilla']:03d}_c{n:02d}", "novela": h["titulo"],
                   "duration": 10, "cast": ["Fresa", "Sirvientes"], "refine": True,
                   "historia_es": frase, "historia_completa": h.get("completa", h["resumen"]),
                   "status": "en cola",
                   "prompt": prompt_clip(n, frase)})
            STATE["jobs"] = jobs
            run_all(jobs)
        except Exception as e:
            log(f"Infinito: error {e}, reintento en 30 s")
            _t.sleep(30)
    log("Farmear Infinito detenido")

def run_all(jobs):
    STATE["running"] = True
    for job in jobs:
        job["status"] = "personaje" if job.get('type')=='image' else 'generando clip'; job["t0"] = time.time()
        try:
            files = farm.run_job(job)
            job["files"] = files; job["status"] = "listo"
            log(f"{job['name']} listo")
        except Exception as e:
            job["status"] = "error"; job["error"] = str(e); log(f"{job['name']} ERROR {e}")
    STATE["running"] = False
    log("Cola terminada")

HTML = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<title>FrutiFarm</title><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{margin:0;font-family:Segoe UI,system-ui;background:#12101a;color:#f2eefc}
header{padding:18px 24px;background:linear-gradient(90deg,#7b1e3b,#b8860b);display:flex;justify-content:space-between;align-items:center}
h1{margin:0;font-size:26px} .sub{opacity:.85;font-size:13px}
main{display:grid;grid-template-columns:1fr 380px;gap:16px;padding:16px}
.card{background:#1d1a2b;border:1px solid #332d4d;border-radius:14px;padding:16px}
button{background:#e63946;color:#fff;border:0;padding:12px 22px;border-radius:10px;font-size:16px;cursor:pointer}
button:disabled{background:#555}
.job{border:1px solid #332d4d;border-radius:12px;padding:12px;margin:10px 0;background:#171423}
.bar{height:12px;background:#2a2440;border-radius:8px;overflow:hidden;margin-top:8px}
.fill{height:100%;background:repeating-linear-gradient(45deg,#e63946 0 14px,#ffb703 14px 28px);background-size:40px 100%;animation:move 1s linear infinite;width:0%;transition:width 1s}@keyframes move{to{background-position:40px 0}}
video{width:180px;border-radius:10px;margin-top:8px}
textarea{width:100%;height:220px;background:#0f0d18;color:#cfc7ff;border:1px solid #332d4d;border-radius:10px;padding:10px;box-sizing:border-box}
#log{font-family:Consolas,monospace;font-size:12px;white-space:pre-wrap;max-height:300px;overflow:auto}
.pill{padding:3px 10px;border-radius:20px;background:#2a2440;font-size:12px}
.ok{color:#7bf1a8}.err{color:#ff8fa3}
@media(max-width:900px){main{grid-template-columns:1fr}}
</style></head><body>
<header><div><h1>🍓 FrutiFarm</h1><div class="sub">Fábrica de frutinovelas · ComfyUI local · beta 4</div></div>
<div><span id="alive" class="pill">ComfyUI: …</span> <span id="stats" class="pill">VRAM/RAM: …</span></div></header>
<main>
<section class="card"><h2>🎬 Producción: personajes → clips → escalado</h2><div id="jobs"></div>
<button id="go" onclick="start()">▶ Farmear todo</button> <button id="inf" onclick="infinito()" style="background:#7b2d8b">♾️ Farmear Infinito</button></section>
<aside>
<div class="card" style="margin-top:16px"><h2>🗂️ Biblioteca: historias ya hechas</h2><div id="biblioteca"></div></div>
<div class="card" style="margin-top:16px"><h2>📚 Historias</h2>
<div id="historias"></div></div>
<div class="card" style="margin-top:16px"><h2>Registro</h2><div id="log"></div></div>
</aside></main>
<div id="modal" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.7);z-index:9" onclick="this.style.display='none'">
<div style="max-width:640px;margin:8vh auto;background:#1d1a2b;border-radius:16px;padding:24px" onclick="event.stopPropagation()">
<h2 id="mtitulo"></h2><p id="mtexto" style="line-height:1.6"></p>
<button onclick="document.getElementById('modal').style.display='none'">Cerrar</button></div></div>
<script>
async function refresh(){
 const s=await (await fetch('/api/state')).json();
 document.getElementById('alive').textContent='ComfyUI: '+(s.alive?'conectado ✅':'sin conexión ❌');
 document.getElementById('go').disabled=s.running||!s.alive;
 window._enProd=s.jobs.map(j=>j.novela); if(window._historias)pintarHistorias(window._historias);
 if(s.stats&&s.stats.vram_total)document.getElementById('stats').textContent=
  `🎮 VRAM ${(s.stats.vram_total-s.stats.vram_libre).toFixed(1)}/${s.stats.vram_total} GB · 🧠 RAM ${(s.stats.ram_total-s.stats.ram_libre).toFixed(1)}/${s.stats.ram_total} GB`;
 let lastNovela='';
 document.getElementById('jobs').innerHTML=s.jobs.map((j,idx)=>{
  const hermanos=s.jobs.filter(x=>x.novela===j.novela);
  const totalSeg=hermanos.reduce((a,x)=>a+(x.duration||10),0);
  const head=(j.novela&&j.novela!==lastNovela)?`<h3 style="margin:18px 0 4px">📺 Novela: ${j.novela} <span class="pill">🎞️ ${hermanos.length} clip(s) · ⏱️ ${Math.floor(totalSeg/60)}:${String(totalSeg%60).padStart(2,'0')} total</span> <button style="padding:4px 12px;font-size:13px" onclick="verHistoria('${(j.novela||'').replace(/'/g,'')}','${(j.historia_completa||j.historia_es||'').replace(/'/g,'')}')">📖 Ver Historia</button> <button style="padding:4px 12px;font-size:13px;background:#7b2d8b" onclick="continuar('${(j.novela||'').replace(/'/g,'')}')">➕ Capítulo siguiente</button></h3>`:''; lastNovela=j.novela||lastNovela;
  const pct=j.status=='listo'?100:j.status=='generando'?Math.min(95,Math.round((Date.now()/1000-j.t0)/3)):0;
  const vid=j.status=='listo'?`<button style="padding:4px 12px;font-size:13px;background:#2a7f62" onclick="abrirCarpeta('${(j.novela||'').replace(/'/g,'')}')">📂 Abrir carpeta</button>`:'';
  return head+`<div class="job"><b>${j.name}</b> <span class="pill">${j.type=='image'?'🎨 personaje':'🎬 clip'} · ${j.duration||10}s</span>
  ${j.refine?'<span class="pill">⬆️ escala 2x + 60fps</span>':''}
  ${(j.cast||[]).map(c=>`<span class="pill">${c}</span>`).join('')}
  <div style="opacity:.75;font-size:13px;margin-top:6px">${j.historia_es||(j.prompt||'').slice(0,180)+'…'}</div>
  <span class="${j.status=='listo'?'ok':j.status=='error'?'err':''}">${j.status||'en espera'}</span>
  <button style="padding:3px 10px;font-size:12px;background:#8b2635;float:right" onclick="eliminar(${idx})">🗑️ Eliminar</button>
  <button style="padding:3px 10px;font-size:12px;background:#b7791f;float:right;margin-right:6px" onclick="arreglar(${idx})">🛠️ Arreglar Clip</button>
  <button style="padding:3px 10px;font-size:12px;background:#444;float:right;margin-right:6px" onclick="verPrompt(${idx})">👁️ Ver Prompt</button>
  <div class="bar"><div class="fill" style="width:${pct}%"></div></div>${j.status&&j.status.includes('generando')?`<div style='font-size:12px;opacity:.8'>⏳ ${pct}% · termina en ~${Math.max(0,Math.round(300-(Date.now()/1000-j.t0)))} s</div>`:''}${vid}
  ${j.error?`<div class="err">${j.error}</div>`:''}</div>`}).join('')||'<p>Sin trabajos. Edita jobs.json a la derecha.</p>';
 document.getElementById('log').textContent=s.log.join('\\n');
}
function verHistoria(t,x){document.getElementById('mtitulo').textContent=t;
  document.getElementById('mtexto').textContent=x;document.getElementById('modal').style.display='block'}
 async function infinito(){const r=await (await fetch('/api/infinito',{method:'POST'})).json();
  document.getElementById('inf').textContent=r.infinito?'⏹️ Detener Infinito':'♾️ Farmear Infinito';refresh()}
 async function continuar(novela){await fetch('/api/continuar',{method:'POST',body:JSON.stringify({novela})});refresh()}
 async function arreglar(i){
  const error=prompt('¿Qué salió mal en este clip? Escríbelo y lo regenero corregido:');
  if(!error)return;
  await fetch('/api/arreglar',{method:'POST',body:JSON.stringify({i,error})});refresh()}
 async function abrirCarpeta(novela){await fetch('/api/carpeta',{method:'POST',body:JSON.stringify({novela})})}
 async function verPrompt(i){const s=await (await fetch('/api/state')).json();const j=s.jobs[i];
  const nuevo=prompt('Prompt del clip '+j.name+' (edítalo y guarda):',j.prompt);
  if(nuevo&&nuevo!==j.prompt)await fetch('/api/prompt',{method:'POST',body:JSON.stringify({i,prompt:nuevo})});refresh()}
 async function eliminar(i){await fetch('/api/eliminar',{method:'POST',body:JSON.stringify({i})});refresh()}
 async function anadir(i,btn){await fetch('/api/anadir',{method:'POST',body:JSON.stringify({i})});
  btn.textContent='✅ En producción';btn.disabled=true;refresh();cargarBiblioteca()}
 async function cambiar(i){const hs=await (await fetch('/api/historia/cambiar',{method:'POST',body:JSON.stringify({i})})).json();pintarHistorias(hs)}
 function pintarHistorias(hs){window._historias=hs;document.getElementById('historias').innerHTML=hs.map((h,i)=>
  `<div class="job"><b>${h.titulo}</b> <span class="pill">${h.fuente}</span>
   <div style="opacity:.8;font-size:13px;margin:4px 0">${h.resumen}</div>
   <button style="padding:4px 12px;font-size:13px" onclick="verHistoria('${h.titulo.replace(/'/g,'')}','${(h.completa||h.resumen).replace(/'/g,'')}')">📖 Ver Historia</button>
   ${window._enProd&&window._enProd.includes(h.titulo)
   ?'<button style="padding:4px 12px;font-size:13px;background:#2a7f62" disabled>✅ En producción</button>'
   :`<button style="padding:4px 12px;font-size:13px;background:#2a7f62" onclick="anadir(${i},this)">➕ Añadir a producción</button>`}
   <button style="padding:4px 12px;font-size:13px;background:#555" onclick="cambiar(${i})">🔄 Cambiar esta</button></div>`).join('')}
 async function start(){await fetch('/api/start',{method:'POST'});refresh()}
async function cargarHistorias(){
  document.getElementById('historias').innerHTML='<p>Buscando en TuSecreto y el banco…</p>';
  const hs=await (await fetch('/api/historias')).json();
  pintarHistorias(hs);
 }
cargarHistorias();cargarBiblioteca();
async function cargarBiblioteca(){
 const reg=await (await fetch('/api/biblioteca')).json();
 document.getElementById('biblioteca').innerHTML=reg.length?reg.map(r=>
  `<div class="job"><b>${r.titulo}</b> <span class="pill">📺 ${r.capitulos} capítulo(s)</span>
   <div style="margin-top:6px">
   <button style="padding:4px 12px;font-size:13px" onclick="verHistoria('${r.titulo.replace(/'/g,'')}','${(r.completa||'').replace(/'/g,'')}')">📖 Ver Historia</button>
   <button style="padding:4px 12px;font-size:13px;background:#7b2d8b" onclick="continuar('${r.titulo.replace(/'/g,'')}')">➕ Capítulo siguiente</button></div></div>`).join('')
 :'<p style="opacity:.7">Aún no hay historias registradas.</p>';
}
refresh();setInterval(refresh,2000);
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send_body(self, body, ctype="application/json"):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(200); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/":
            self.send_body(HTML, "text/html; charset=utf-8")
        elif self.path == "/api/state":
            self.send_body(json.dumps({"alive": comfy_alive(), "running": STATE["running"],
                                   "jobs": STATE["jobs"], "log": STATE["log"], "stats": stats(), "infinito": STATE["infinito"]}))
        elif self.path == "/api/biblioteca":
            self.send_body(json.dumps(cargar_registro(), ensure_ascii=False))
        elif self.path == "/api/historias":
            if not STATE["historias"]: STATE["historias"] = historias()
            self.send_body(json.dumps(STATE["historias"], ensure_ascii=False))
        elif self.path == "/api/jobs":
            self.send_body(open(os.path.join(BASE, "jobs.json"), encoding="utf-8").read())
        elif self.path.startswith("/files/"):
            name = urllib.parse.unquote(self.path[7:])
            path = os.path.join(BASE, name.replace("/", os.sep))
            if os.path.exists(path):
                data = open(path, "rb").read()
                ctype = "video/mp4" if path.endswith(".mp4") else "image/png"
                rng = self.headers.get("Range")
                if rng and path.endswith(".mp4"):
                    m = re.match(r"bytes=(\d+)-(\d*)", rng)
                    start = int(m.group(1)); end = int(m.group(2)) if m.group(2) else len(data) - 1
                    end = min(end, len(data) - 1)
                    self.send_response(206)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Range", f"bytes {start}-{end}/{len(data)}")
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Length", str(end - start + 1))
                    self.end_headers(); self.wfile.write(data[start:end + 1])
                else:
                    self.send_body(data, ctype)
            else:
                self.send_response(404); self.end_headers()
        else:
            self.send_response(404); self.end_headers()
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); body = self.rfile.read(n)
        if self.path == "/api/jobs":
            try:
                jobs = json.loads(body)
                json.dump(jobs, open(os.path.join(BASE, "jobs.json"), "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1)
                STATE["jobs"] = jobs; self.send_body('{"ok":true}')
            except Exception as e:
                self.send_response(400); self.end_headers(); self.wfile.write(str(e).encode())
        elif self.path == "/api/historia/cambiar":
            data = json.loads(body or b"{}"); i = data.get("i", 0)
            if not STATE["historias"]: STATE["historias"] = historias()
            visibles = {h["titulo"] for h in STATE["historias"]}
            candidatas = [h for h in historias() if h["titulo"] not in visibles]
            if candidatas:
                STATE["semilla"] += 1
                STATE["historias"][i] = candidatas[STATE["semilla"] % len(candidatas)]
            self.send_body(json.dumps(STATE["historias"], ensure_ascii=False))
        elif self.path == "/api/anadir":
            data = json.loads(body or b"{}")
            if not STATE["historias"]: STATE["historias"] = historias()
            h = STATE["historias"][data.get("i", 0)]
            frases = [f.strip() for f in re.split(r"(?<=[.!?])\s+", h.get("completa", h["resumen"])) if len(f.strip()) > 20][:6]
            ep = len({j["novela"] for j in STATE["jobs"]}) + 1
            for n, frase in enumerate(frases, 1):
                STATE["jobs"].append({
                   "name": f"EP{ep:03d}_c{n:02d}", "novela": h["titulo"],
                   "duration": 10, "cast": ["Fresa", "Sirvientes"], "refine": True,
                   "historia_es": frase, "historia_completa": h.get("completa", h["resumen"]),
                   "status": "en cola",
                   "prompt": prompt_clip(n, frase)})
            guardar_registro(h["titulo"], h.get("completa", h["resumen"])); persistir()
            log(f"Añadida a producción: {h['titulo']}")
            self.send_body('{"ok":true}')
        elif self.path == "/api/continuar":
            data = json.loads(body or b"{}"); titulo = data.get("novela", "")
            previos = [j for j in STATE["jobs"] if j["novela"] == titulo]
            cap = (max([j.get("capitulo", 1) for j in previos], default=1) + 1) if previos else next((r.get("capitulos", 1) + 1 for r in cargar_registro() if r["titulo"] == titulo), 2)
            completa = previos[0].get("historia_completa", "") if previos else next((r["completa"] for r in cargar_registro() if r["titulo"] == titulo), "")
            beats = [f"Capítulo {cap}: la verdad sale a la luz y nadie puede fingir que no pasó.",
                     "La villana contraataca con una mentira nueva.",
                     "Aparece una prueba que cambia todo: una carta, una llave o una grabación.",
                     "La protagonista decide y camina a enfrentar a la familia.",
                     "Confrontación en la sala: todos escuchan la frase que duele.",
                     "Cliffhanger: suena el timbre y entra quien nadie esperaba. Continuará…"]
            ep = previos[0]["name"].split("_")[0] if previos else "EP001"
            for n, frase in enumerate(beats, 1):
                STATE["jobs"].append({
                   "name": f"{ep}_cap{cap}_c{n:02d}", "novela": titulo, "capitulo": cap,
                   "duration": 10, "cast": ["Fresa", "Sirvientes"], "refine": True,
                   "historia_es": frase, "historia_completa": completa, "status": "en cola",
                   "prompt": prompt_clip(n, frase)})
            guardar_registro(titulo, completa, cap); persistir(); log(f"Capítulo {cap} añadido: {titulo}")
            self.send_body('{"ok":true}')
        elif self.path == "/api/arreglar":
            data = json.loads(body or b"{}"); i = data.get("i", -1); error = data.get("error", "")
            if 0 <= i < len(STATE["jobs"]):
                job = STATE["jobs"][i]
                job["prompt"] = job["prompt"] + f" IMPORTANT CORRECTION, fix this mistake from the previous take: {error}. Keep everything else the same."
                job["status"] = "en cola"; job["files"] = []
                log(f"Arreglando {job['name']}: {error}")
                if not STATE["running"]:
                    threading.Thread(target=run_all, args=([job],), daemon=True).start()
            self.send_body('{"ok":true}')
        elif self.path == "/api/carpeta":
            data = json.loads(body or b"{}")
            folder = os.path.join(BASE, "Novelas", data.get("novela", ""))
            os.makedirs(folder, exist_ok=True)
            try: os.startfile(folder)
            except Exception: pass
            self.send_body('{"ok":true}')
        elif self.path == "/api/prompt":
            data = json.loads(body or b"{}"); i = data.get("i", -1)
            if 0 <= i < len(STATE["jobs"]):
                STATE["jobs"][i]["prompt"] = data.get("prompt", ""); persistir()
            self.send_body('{"ok":true}')
        elif self.path == "/api/eliminar":
            data = json.loads(body or b"{}")
            i = data.get("i", -1)
            if 0 <= i < len(STATE["jobs"]) and STATE["jobs"][i].get("status") not in ("generando clip", "personaje"):
                persistir(); log(f"Eliminado de producción: {STATE['jobs'][i]['name']}")
                STATE["jobs"].pop(i)
            self.send_body('{"ok":true}')
        elif self.path == "/api/infinito":
            STATE["infinito"] = not STATE["infinito"]
            if STATE["infinito"] and not STATE["running"]:
                threading.Thread(target=loop_infinito, daemon=True).start()
            self.send_body(json.dumps({"infinito": STATE["infinito"]}))
        elif self.path == "/api/start" and not STATE["running"]:
            threading.Thread(target=run_all, args=(STATE["jobs"],), daemon=True).start()
            self.send_body('{"ok":true}')
        else:
            self.send_body('{"ok":false}')

if __name__ == "__main__":
    os.chdir(BASE)
    print("FrutiFarm en http://127.0.0.1:8765")
    threading.Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:8765")).start()
    ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
