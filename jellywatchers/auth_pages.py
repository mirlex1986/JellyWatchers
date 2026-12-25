"""Страницы первичной настройки (/setup) и входа (/login)."""

SETUP_HTML = r'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JellyWatchersServer — первичная настройка</title>
<style>
:root{color-scheme:dark;--bg:#080c13;--panel:#111924;--panel2:#151f2c;--border:#283446;--text:#eef3fa;--muted:#93a3b8;--dim:#6f7f94;--amber:#f0a828;--amber2:#f7be4f;--ok:#55d892;--err:#ff8f8f}
*{box-sizing:border-box}
html,body{min-height:100%}
body{margin:0;background:radial-gradient(900px 500px at 85% -10%,rgba(240,168,40,.14),transparent 60%),radial-gradient(700px 500px at 0% 110%,rgba(76,194,255,.08),transparent 60%),var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-size:15px;line-height:1.5}
a{color:var(--amber2)}
.wrap{max-width:860px;margin:0 auto;padding:26px 18px 40px}
.top{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:22px}
.brand{display:flex;align-items:center;gap:12px;min-width:0}
.logo{display:grid;place-items:center;width:46px;height:46px;border-radius:13px;background:linear-gradient(135deg,var(--amber2),#df8c12);color:#181108;font-weight:800;font-size:16px;letter-spacing:.4px;flex:none}
.brand b{display:block;font-size:17px;line-height:1.2}
.brand span{display:block;color:var(--dim);font-size:12px;margin-top:2px}
.langbox{display:flex;align-items:center;gap:8px;color:var(--muted);font-size:12.5px;white-space:nowrap}
select,input{font:inherit;color:var(--text);background:var(--panel2);border:1px solid var(--border);border-radius:10px;padding:10px 12px;outline:none;min-width:0}
select:focus,input:focus{border-color:var(--amber);box-shadow:0 0 0 3px rgba(240,168,40,.14)}
.langbox select{padding:7px 10px;border-radius:9px}
.steps{display:flex;gap:8px;list-style:none;padding:0;margin:0 0 16px;flex-wrap:wrap}
.steps li{font-size:12px;color:var(--dim);border:1px solid var(--border);background:#101722;border-radius:999px;padding:5px 11px}
.steps li.active{color:#181108;background:var(--amber);border-color:var(--amber);font-weight:700}
.steps li.done{color:var(--ok);border-color:#245642;background:#12241d}
.steps li .n{opacity:.75;margin-right:4px}
.card{background:linear-gradient(180deg,#121b27,#0f1621);border:1px solid var(--border);border-radius:18px;padding:26px 28px 24px;box-shadow:0 18px 50px rgba(0,0,0,.35)}
.card h1{font-size:22px;line-height:1.25;margin:0 0 10px}
.card .muted{color:var(--muted);margin:0 0 18px;font-size:14px}
label{display:block;font-size:13px;color:#c7d3e2;margin:15px 0 6px;font-weight:600}
label.check,label.radio{display:flex;align-items:flex-start;gap:9px;font-weight:500;color:var(--text);margin:12px 0 4px;cursor:pointer}
label.check input,label.radio input{width:17px;height:17px;margin:2px 0 0;accent-color:var(--amber);flex:none}
.card input:not([type=checkbox]):not([type=radio]),.card select{width:100%}
.hint{color:var(--dim);font-size:12.5px;margin:7px 0 0;line-height:1.45}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.seg{display:flex;gap:8px;margin:16px 0 4px;flex-wrap:wrap}
.segbtn{font:inherit;font-size:13px;color:var(--muted);background:#101722;border:1px solid var(--border);border-radius:10px;padding:9px 13px;cursor:pointer}
.segbtn.active{color:var(--text);border-color:var(--amber);background:#211b10;font-weight:600}
button{font:inherit;cursor:pointer;border-radius:10px;padding:10px 16px;border:1px solid transparent;transition:filter .15s,opacity .15s}
button:hover:not(:disabled){filter:brightness(1.08)}
button:disabled{opacity:.45;cursor:not-allowed}
.primary{background:linear-gradient(135deg,var(--amber2),#df8c12);color:#181108;font-weight:700}
.secondary{background:#172231;border-color:var(--border);color:#dbe5f1}
.actions{display:flex;justify-content:space-between;gap:10px;margin-top:22px;flex-wrap:wrap}
.row{display:flex;align-items:center;gap:12px;margin-top:18px;flex-wrap:wrap}
.status{font-size:13px;color:var(--muted);min-height:20px}
.status.ok{color:var(--ok)}
.status.err{color:var(--err)}
.status.big{font-size:15px;margin:14px 0 8px}
.ok{color:var(--ok)}
.warn{color:#f7d58a;background:#272113;border:1px solid #5a4920;border-radius:10px;padding:10px 12px;font-size:13px}
[hidden]{display:none!important}
details{margin-top:16px;border:1px solid var(--border);border-radius:12px;padding:10px 14px;background:#0e1621}
summary{cursor:pointer;color:#c7d3e2;font-size:13.5px;font-weight:600}
footer{margin-top:18px;text-align:center;color:var(--dim);font-size:12px}
@media(max-width:600px){.wrap{padding:16px 12px 30px}.card{padding:20px 16px 18px;border-radius:15px}.card h1{font-size:20px}.langbox{width:100%;justify-content:space-between}.steps li{font-size:11px;padding:4px 8px}}
</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <div class="brand"><span class="logo">JW</span><div><b>JellyWatchersServer</b><span>Первичная настройка</span></div></div>
    <label class="langbox">Язык интерфейса
      <select id="langSelect" onchange="setLanguage(this.value)">
        <option value="auto">Авто</option>
        <option value="ru">Русский</option>
        <option value="en">English</option>
      </select>
    </label>
  </header>

  <ol class="steps" id="steps">
    <li data-step="code"><span class="n">1</span>Код</li>
    <li data-step="jellyfin"><span class="n">2</span>Jellyfin</li>
    <li data-step="access"><span class="n">3</span>Доступ</li>
    <li data-step="auth"><span class="n">4</span>Вход</li>
    <li data-step="extra"><span class="n">5</span>Готово</li>
  </ol>

  <main class="card">
    <div id="loading" class="muted">Загрузка…</div>

    <section id="step-code" hidden>
      <h1>Подтвердите код настройки</h1>
      <p class="muted">Код напечатан в терминале при запуске сервиса. Он нужен, чтобы мастер не мог открыть посторонний в локальной сети.</p>
      <div id="codeDone" class="hidden">
        <p class="ok">Код подтверждён.</p>
        <button type="button" class="primary" onclick="showStep('jellyfin')">Далее</button>
      </div>
      <form id="codeForm">
        <label for="setupCode">Одноразовый код</label>
        <input id="setupCode" class="mono" autocomplete="off" placeholder="XXXX-XXXX-XXXX" spellcheck="false" autocapitalize="characters">
        <p class="hint">Если код утерян, на сервере выполните: python3 run.py --regenerate-setup-code</p>
        <div class="row"><button type="submit" class="primary" id="codeBtn">Проверить код</button><span id="codeStatus" class="status"></span></div>
      </form>
    </section>

    <section id="step-jellyfin" hidden>
      <h1>Подключение к Jellyfin</h1>
      <p class="muted">Сервис читает статистику и медиатеку через Jellyfin API и ничего не меняет в вашей библиотеке.</p>
      <label for="jellyfinUrl">Адрес Jellyfin</label>
      <input id="jellyfinUrl" type="url" placeholder="http://127.0.0.1:8096" spellcheck="false">
      <div class="seg" role="group" aria-label="Способ доступа к Jellyfin">
        <button type="button" id="modeKey" class="segbtn active" onclick="setJellyfinMode('key')">API-ключ</button>
        <button type="button" id="modeLogin" class="segbtn" onclick="setJellyfinMode('login')">Логин и пароль администратора</button>
      </div>
      <div id="keyFields">
        <label for="apiKey">API-ключ Jellyfin</label>
        <input id="apiKey" type="password" autocomplete="off" placeholder="Ключ из панели Jellyfin">
        <p class="hint" id="keyHint">Панель управления Jellyfin → API-ключи → создать ключ для JellyWatchers.</p>
      </div>
      <div id="loginFields" hidden>
        <label for="jfUser">Логин администратора Jellyfin</label>
        <input id="jfUser" autocomplete="username">
        <label for="jfPass">Пароль администратора Jellyfin</label>
        <input id="jfPass" type="password" autocomplete="current-password">
        <p class="hint">По логину и паролю сервис получит API-токен и сохранит его в защищённом конфиге.</p>
      </div>
      <label for="publicUrl">Публичный адрес Jellyfin (необязательно)</label>
      <input id="publicUrl" type="url" placeholder="http://192.168.0.10:8096" spellcheck="false">
      <p class="hint">Нужен для ссылок «Открыть в Jellyfin», если сервис обращается к Jellyfin по 127.0.0.1, а дашборд открыт с других устройств.</p>
      <div class="row">
        <button type="button" class="secondary" id="testBtn" onclick="testConnection()">Проверить подключение</button>
        <span id="testStatus" class="status"></span>
      </div>
      <div class="actions">
        <button type="button" class="secondary" onclick="showStep('code')">Назад</button>
        <button type="button" class="primary" id="toAccess" onclick="showStep('access')" disabled>Далее</button>
      </div>
    </section>

    <section id="step-access" hidden>
      <h1>Доступ к дашборду</h1>
      <p class="muted">Выберите, где будет открываться дашборд. Адрес и порт применятся после завершения мастера — сервис перезапустится автоматически.</p>
      <label>Слушать адрес</label>
      <label class="radio"><input type="radio" name="listenHost" value="127.0.0.1" checked> Только этот компьютер (127.0.0.1)</label>
      <p class="hint">Безопасный вариант для reverse proxy или SSH-туннеля: снаружи порт недоступен.</p>
      <label class="radio"><input type="radio" name="listenHost" value="0.0.0.0"> Вся локальная сеть (0.0.0.0)</label>
      <p class="hint">Дашборд будет доступен с других устройств в сети. Включите вход по паролю на следующем шаге.</p>
      <label for="listenPort">Порт</label>
      <input id="listenPort" type="number" min="1" max="65535" step="1" value="8080">
      <div class="actions">
        <button type="button" class="secondary" onclick="showStep('jellyfin')">Назад</button>
        <button type="button" class="primary" onclick="showStep('auth')">Далее</button>
      </div>
    </section>

    <section id="step-auth" hidden>
      <h1>Вход в дашборд</h1>
      <p class="muted">Логин и пароль защищают дашборд от посторонних. Пароль хранится только в виде хеша.</p>
      <label class="check"><input type="checkbox" id="authEnabled" checked onchange="refreshAuthFields()"> Включить вход по логину и паролю</label>
      <div id="authFields">
        <label for="authUser">Логин</label>
        <input id="authUser" autocomplete="username" value="admin">
        <label for="authPass">Пароль</label>
        <input id="authPass" type="password" autocomplete="new-password" placeholder="Не короче 6 символов">
        <label for="authPass2">Повторите пароль</label>
        <input id="authPass2" type="password" autocomplete="new-password">
      </div>
      <p id="authWarning" class="warn hidden">Дашборд будет доступен всей локальной сети без пароля. Включать так не рекомендуется.</p>
      <p id="authStatus" class="status err"></p>
      <div class="actions">
        <button type="button" class="secondary" onclick="showStep('access')">Назад</button>
        <button type="button" class="primary" onclick="goExtra()">Далее</button>
      </div>
    </section>

    <section id="step-extra" hidden>
      <h1>Дополнительно</h1>
      <label for="syncInterval">Синхронизация с Jellyfin, мин</label>
      <input id="syncInterval" type="number" min="1" max="1440" step="1" value="15">
      <label class="check"><input type="checkbox" id="externalImages" checked> Искать постеры актёров вне Jellyfin (TMDb, TVDB, Wikidata)</label>
      <details>
        <summary>Ключи внешних источников (необязательно)</summary>
        <label for="tmdbKey">API-ключ TMDb</label>
        <input id="tmdbKey" type="password" autocomplete="off">
        <label for="tvdbKey">API-ключ TVDB</label>
        <input id="tvdbKey" type="password" autocomplete="off">
        <label for="tvdbPin">PIN TVDB</label>
        <input id="tvdbPin" autocomplete="off">
      </details>
      <p class="hint">После завершения сервис запустит первую синхронизацию медиатеки и истории. Это может занять до минуты.</p>
      <div class="row">
        <button type="button" class="primary" id="finishBtn" onclick="finishSetup()">Завершить настройку</button>
        <span id="finishStatus" class="status"></span>
      </div>
      <div class="actions">
        <button type="button" class="secondary" onclick="showStep('auth')">Назад</button>
      </div>
    </section>

    <section id="step-done" hidden>
      <h1>Настройка сохранена</h1>
      <p class="muted">Сервис перезапускается и запускает первую синхронизацию.</p>
      <div id="doneStatus" class="status big">Ожидаем запуск сервиса…</div>
      <p id="doneLink" class="hint"></p>
    </section>
  </main>
  <footer>JellyWatchersServer · локальная статистика Jellyfin <span id="appVersion"></span></footer>
</div>
<script>
(function(){
const JW=window.JW_I18N||{lang:'ru',errors:{},selected:'auto'};
const LANG=JW.lang==='en'?'en':'ru';
const $=id=>document.getElementById(id);
const STEPS=['code','jellyfin','access','auth','extra'];
const TXT={
  loading:'Загрузка…',
  loadError:'Не удалось загрузить состояние настройки. Обновите страницу.',
  codeRequired:'Введите одноразовый код',
  checking:'Проверяем подключение…',
  connected:'Подключение работает',
  needUrl:'Укажите адрес Jellyfin',
  needKey:'Укажите API-ключ Jellyfin',
  needLogin:'Укажите логин и пароль администратора Jellyfin',
  needAuthUser:'Укажите логин для входа',
  passwordShort:'Пароль должен быть не короче 6 символов',
  passwordMismatch:'Пароли не совпадают',
  saving:'Сохраняем настройки…',
  waitRestart:'Ожидаем запуск сервиса…',
  waitLong:'Сервис запускается дольше обычного. Проверьте журнал сервиса.',
  openManually:'Если страница не открылась, перейдите вручную:',
  keyKept:'Ключ уже сохранён — оставьте поле пустым, чтобы не менять.'
};
let state=null;
let jfMode='key';
let inited=false;
function msg(code,fallback){
  if(LANG==='en' && JW.errors && JW.errors[code]) return JW.errors[code];
  return fallback;
}
function setLanguage(value){
  if(!['auto','ru','en'].includes(value)) return;
  try{localStorage.setItem('jw_lang_v1',value)}catch(e){}
  document.cookie='jw_lang='+value+'; Path=/; Max-Age=31536000; SameSite=Lax';
  location.reload();
}
function setStatus(el,kind,text){
  el.textContent=text||'';
  el.className='status'+(kind?' '+kind:'');
}
async function request(path,body){
  const opts=body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'};
  const r=await fetch(path,opts);
  let data=null;
  try{data=await r.json()}catch(e){}
  if(!r.ok){
    const code=data&&data.error_code;
    const text=msg(code,(data&&data.error)||('HTTP '+r.status));
    const err=new Error(text);err.code=code;throw err;
  }
  return data||{};
}
function getListenHost(){
  const el=document.querySelector('input[name="listenHost"]:checked');
  return el?el.value:'127.0.0.1';
}
function refreshAuthFields(){
  const enabled=$('authEnabled').checked;
  $('authFields').classList.toggle('hidden',!enabled);
  const needWarn=getListenHost()==='0.0.0.0' && !enabled;
  $('authWarning').classList.toggle('hidden',!needWarn);
  $('authStatus').textContent='';
}
function showStep(name){
  if(!state) return;
  if(!state.verified) name='code';
  if(name==='code' && state.verified){
    $('codeForm').classList.add('hidden');
    $('codeDone').classList.remove('hidden');
  }
  let idx=STEPS.indexOf(name);
  if(idx<0){name='code';idx=0;}
  STEPS.forEach((s,i)=>{
    const sec=$('step-'+s);
    if(sec) sec.hidden=s!==name;
  });
  $('loading').hidden=true;
  document.querySelectorAll('#steps li').forEach((li,i)=>{
    li.classList.toggle('active',i===idx);
    li.classList.toggle('done',i<idx);
  });
  if(name==='auth') refreshAuthFields();
}
function setJellyfinMode(mode){
  jfMode=mode==='login'?'login':'key';
  $('modeKey').classList.toggle('active',jfMode==='key');
  $('modeLogin').classList.toggle('active',jfMode==='login');
  $('keyFields').classList.toggle('hidden',jfMode!=='key');
  $('loginFields').classList.toggle('hidden',jfMode!=='login');
  $('toAccess').disabled=true;
  setStatus($('testStatus'),'','');
}
function jellyfinPayload(){
  const p={jellyfin_url:$('jellyfinUrl').value.trim(),jellyfin_public_url:$('publicUrl').value.trim()};
  if(jfMode==='key'){
    const key=$('apiKey').value.trim();
    if(key) p.api_key=key;
  }else{
    p.username=$('jfUser').value.trim();
    p.password=$('jfPass').value;
  }
  return p;
}
function validateJellyfin(){
  if(!$('jellyfinUrl').value.trim()) return 'needUrl';
  if(jfMode==='key'){
    if(!$('apiKey').value.trim() && !(state&&state.has_jellyfin_key)) return 'needKey';
  }else{
    if(!$('jfUser').value.trim() || !$('jfPass').value) return 'needLogin';
  }
  return '';
}
async function testConnection(){
  const problem=validateJellyfin();
  if(problem){setStatus($('testStatus'),'err',TXT[problem]);$('toAccess').disabled=true;return;}
  const btn=$('testBtn');btn.disabled=true;$('toAccess').disabled=true;
  setStatus($('testStatus'),'',TXT.checking);
  try{
    const r=await request('/api/setup/test-connection',jellyfinPayload());
    const extra=(r.server_name||'Jellyfin')+(r.version?' ('+r.version+')':'');
    setStatus($('testStatus'),'ok',TXT.connected+': '+extra);
    if(state) state.has_jellyfin_key=true;
    $('toAccess').disabled=false;
  }catch(e){
    setStatus($('testStatus'),'err',e.message);
  }finally{btn.disabled=false;}
}
function collect(){
  return {
    jellyfin_url:$('jellyfinUrl').value.trim(),
    jellyfin_public_url:$('publicUrl').value.trim(),
    listen:getListenHost()+':'+$('listenPort').value,
    auth_enabled:$('authEnabled').checked,
    auth_user:$('authUser').value.trim(),
    auth_pass:$('authPass').value,
    sync_interval_minutes:parseInt($('syncInterval').value,10)||15,
    external_images:$('externalImages').checked,
    tmdb_api_key:$('tmdbKey').value.trim(),
    tvdb_api_key:$('tvdbKey').value.trim(),
    tvdb_pin:$('tvdbPin').value.trim()
  };
}
function goExtra(){
  const enabled=$('authEnabled').checked;
  if(enabled){
    if(!$('authUser').value.trim()){setStatus($('authStatus'),'err',TXT.needAuthUser);return;}
    const pass=$('authPass').value;
    const existing=!!(state&&state.auth_user);
    if(!(existing&&pass==='')){
      if(pass.length<6){setStatus($('authStatus'),'err',TXT.passwordShort);return;}
      if(pass!==$('authPass2').value){setStatus($('authStatus'),'err',TXT.passwordMismatch);return;}
    }
  }
  setStatus($('authStatus'),'','');
  showStep('extra');
}
function setButtonBusy(btn,busy,label){
  if(busy){btn.dataset.label=btn.textContent;btn.textContent=label;btn.disabled=true;}
  else{btn.textContent=btn.dataset.label||btn.textContent;btn.disabled=false;}
}
async function verifyCode(){
  const code=$('setupCode').value.trim();
  if(!code){setStatus($('codeStatus'),'err',TXT.codeRequired);return;}
  const btn=$('codeBtn');btn.disabled=true;
  setStatus($('codeStatus'),'','...');
  try{
    await request('/api/setup/verify',{code});
    state.verified=true;
    $('codeDone').classList.remove('hidden');
    $('codeForm').classList.add('hidden');
    setStatus($('codeStatus'),'','');
    showStep('jellyfin');
  }catch(e){
    setStatus($('codeStatus'),'err',e.message);
  }finally{btn.disabled=false;}
}
async function finishSetup(){
  const btn=$('finishBtn');btn.disabled=true;
  setStatus($('finishStatus'),'',TXT.saving);
  const payload=collect();
  Object.assign(payload,jellyfinPayload());
  if(payload.auth_enabled && payload.auth_pass===''){
    delete payload.auth_pass;
  }
  try{
    const result=await request('/api/setup/complete',payload);
    showStepDone(result);
  }catch(e){
    setStatus($('finishStatus'),'err',e.message);
    btn.disabled=false;
  }
}
function showStepDone(result){
  STEPS.forEach(s=>{const sec=$('step-'+s);if(sec)sec.hidden=true;});
  $('step-done').hidden=false;
  $('steps').hidden=true;
  setStatus($('doneStatus'),'','Ожидаем запуск сервиса…');
  const listen=String(result.listen||'');
  const cut=listen.lastIndexOf(':');
  let host=cut>0?listen.slice(0,cut):location.hostname;
  const port=cut>0?listen.slice(cut+1):location.port;
  if(host==='0.0.0.0') host=location.hostname;
  const base=location.protocol+'//'+host+':'+port;
  const target=base+(result.auth_enabled?'/login':'/');
  $('doneLink').innerHTML=TXT.openManually+' <a href="'+target+'">'+target+'</a>';
  const deadline=Date.now()+180000;
  function poll(){
    (async function(){
      try{
        const h=await fetch(base+'/api/health',{cache:'no-store'});
        if(h.ok){
          const s=await fetch(base+'/api/setup/state',{cache:'no-store'});
          if(s.status===404||s.status===409){
            location.href=target;
            return;
          }
        }
      }catch(e){}
      if(Date.now()<deadline){
        setTimeout(poll,1500);
      }else{
        setStatus($('doneStatus'),'err',TXT.waitLong);
      }
    })();
  }
  setTimeout(poll,1200);
}
function hydrate(){
  $('langSelect').value=JW.selected||'auto';
  if(state.jellyfin_url) $('jellyfinUrl').value=state.jellyfin_url;
  if(state.jellyfin_public_url) $('publicUrl').value=state.jellyfin_public_url;
  if(state.has_jellyfin_key){
    $('apiKey').placeholder=TXT.keyKept;
    $('keyHint').textContent=TXT.keyKept;
  }
  document.querySelectorAll('input[name="listenHost"]').forEach(el=>{
    el.checked=el.value===(state.listen_host==='0.0.0.0'?'0.0.0.0':'127.0.0.1');
  });
  $('listenPort').value=state.listen_port||8080;
  $('authEnabled').checked=!!state.auth_enabled;
  if(state.auth_user) $('authUser').value=state.auth_user;
  $('syncInterval').value=state.sync_interval_minutes||15;
  $('externalImages').checked=state.external_images!==false;
  refreshAuthFields();
}
function bind(){
  if(inited) return;
  inited=true;
  $('langSelect').addEventListener('change',e=>setLanguage(e.target.value));
  $('codeForm').addEventListener('submit',e=>{e.preventDefault();verifyCode();});
  document.querySelectorAll('input[name="listenHost"]').forEach(el=>{
    el.addEventListener('change',()=>refreshAuthFields());
  });
  ['jellyfinUrl','apiKey','jfUser','jfPass','publicUrl'].forEach(id=>{
    const el=$(id);
    if(el) el.addEventListener('input',()=>{
      if(id==='publicUrl') return;
      $('toAccess').disabled=true;
      setStatus($('testStatus'),'','');
    });
  });
  $('authEnabled').addEventListener('change',refreshAuthFields);
}
async function init(){
  bind();
  if($('appVersion')) $('appVersion').textContent=JW.app_version?' · v'+JW.app_version:'';
  $('langSelect').value=JW.selected||'auto';
  try{
    state=await request('/api/setup/state');
  }catch(e){
    $('loading').textContent=TXT.loadError;
    return;
  }
  hydrate();
  if(state.verified) showStep('jellyfin'); else showStep('code');
}
Object.assign(window,{setLanguage,refreshAuthFields,showStep,setJellyfinMode,testConnection,goExtra,verifyCode,finishSetup});
init();
})();
</script>
</body>
</html>'''

LOGIN_HTML = r'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JellyWatchersServer — вход</title>
<style>
:root{color-scheme:dark;--bg:#080c13;--panel:#111924;--panel2:#151f2c;--border:#283446;--text:#eef3fa;--muted:#93a3b8;--dim:#6f7f94;--amber:#f0a828;--amber2:#f7be4f;--err:#ff8f8f}
*{box-sizing:border-box}
html,body{min-height:100%}
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:22px;background:radial-gradient(900px 500px at 85% -10%,rgba(240,168,40,.14),transparent 60%),radial-gradient(700px 500px at 0% 110%,rgba(76,194,255,.08),transparent 60%),var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-size:15px;line-height:1.5}
.login-card{width:100%;max-width:410px;background:linear-gradient(180deg,#121b27,#0f1621);border:1px solid var(--border);border-radius:18px;padding:28px 26px 22px;box-shadow:0 18px 50px rgba(0,0,0,.35)}
.brand{display:flex;align-items:center;gap:12px;margin-bottom:20px}
.logo{display:grid;place-items:center;width:44px;height:44px;border-radius:13px;background:linear-gradient(135deg,var(--amber2),#df8c12);color:#181108;font-weight:800;font-size:15px;flex:none}
.brand b{display:block;font-size:16px;line-height:1.2}
.brand span{display:block;color:var(--dim);font-size:12px;margin-top:2px}
h1{font-size:21px;line-height:1.25;margin:0 0 8px}
.muted{color:var(--muted);font-size:13.5px;margin:0 0 18px}
label{display:block;font-size:13px;color:#c7d3e2;margin:14px 0 6px;font-weight:600}
input,select{font:inherit;color:var(--text);background:var(--panel2);border:1px solid var(--border);border-radius:10px;padding:10px 12px;outline:none;width:100%;min-width:0}
input:focus,select:focus{border-color:var(--amber);box-shadow:0 0 0 3px rgba(240,168,40,.14)}
button{font:inherit;cursor:pointer;border-radius:10px;padding:11px 16px;border:1px solid transparent;transition:filter .15s,opacity .15s}
button:hover:not(:disabled){filter:brightness(1.08)}
button:disabled{opacity:.5;cursor:not-allowed}
.primary{width:100%;margin-top:20px;background:linear-gradient(135deg,var(--amber2),#df8c12);color:#181108;font-weight:700}
.status{min-height:20px;margin:12px 0 0;font-size:13px;color:var(--err)}
.langline{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:20px;padding-top:16px;border-top:1px solid var(--border);color:var(--dim);font-size:12.5px}
.langline label{margin:0;font-weight:500;color:var(--dim);font-size:12.5px}
.langline select{width:auto;padding:6px 9px;border-radius:9px;font-size:12.5px}
@media(max-width:460px){.login-card{padding:22px 18px 18px}}
</style>
</head>
<body>
<div class="login-card">
  <div class="brand"><span class="logo">JW</span><div><b>JellyWatchersServer</b><span>статистика Jellyfin <span id="appVersion"></span></span></div></div>
  <h1>Вход в JellyWatchersServer</h1>
  <p class="muted">Введите логин и пароль, заданные при настройке сервиса.</p>
  <form id="loginForm">
    <label for="loginUser">Логин</label>
    <input id="loginUser" autocomplete="username" autofocus spellcheck="false">
    <label for="loginPass">Пароль</label>
    <input id="loginPass" type="password" autocomplete="current-password">
    <button type="submit" class="primary" id="loginBtn">Войти</button>
    <p id="loginStatus" class="status"></p>
  </form>
  <div class="langline">
    <label for="langSelect">Язык интерфейса</label>
    <select id="langSelect" onchange="setLanguage(this.value)">
      <option value="auto">Авто</option>
      <option value="ru">Русский</option>
      <option value="en">English</option>
    </select>
  </div>
</div>
<script>
(function(){
const JW=window.JW_I18N||{lang:'ru',errors:{},selected:'auto'};
const LANG=JW.lang==='en'?'en':'ru';
const $=id=>document.getElementById(id);
const TXT={entering:'Входим…',needLogin:'Введите логин и пароль',bad:'Неверный логин или пароль'};
function msg(code,fallback){
  if(LANG==='en' && JW.errors && JW.errors[code]) return JW.errors[code];
  return fallback;
}
function setLanguage(value){
  if(!['auto','ru','en'].includes(value)) return;
  try{localStorage.setItem('jw_lang_v1',value)}catch(e){}
  document.cookie='jw_lang='+value+'; Path=/; Max-Age=31536000; SameSite=Lax';
  location.reload();
}
(async function initLang(){
  let saved=null;
  try{saved=localStorage.getItem('jw_lang_v1')}catch(e){}
  if(saved==='auto'||saved==='ru'||saved==='en'){
    const m=document.cookie.match(/(?:^|; )jw_lang=([^;]*)/);
    const cur=decodeURIComponent(m?m[1]:'auto');
    if(saved!==cur){
      document.cookie='jw_lang='+saved+'; Path=/; Max-Age=31536000; SameSite=Lax';
      location.reload();
    }
  }
})();
$('langSelect').value=JW.selected||'auto';
if($('appVersion')) $('appVersion').textContent=JW.app_version?' · v'+JW.app_version:'';
$('loginForm').addEventListener('submit',async function(e){
  e.preventDefault();
  const username=$('loginUser').value.trim();
  const password=$('loginPass').value;
  if(!username||!password){
    $('loginStatus').textContent=TXT.needLogin;
    return;
  }
  const btn=$('loginBtn');btn.disabled=true;$('loginStatus').textContent=TXT.entering;
  try{
    const r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username,password})});
    let d=null;try{d=await r.json()}catch(err){}
    if(!r.ok){
      $('loginStatus').textContent=msg(d&&d.error_code, (d&&d.error)||TXT.bad);
      btn.disabled=false;
      return;
    }
    location.href='/';
  }catch(err){
    $('loginStatus').textContent=TXT.bad;
    btn.disabled=false;
  }
});
window.setLanguage=setLanguage;
})();
</script>
</body>
</html>'''
