"""Дашборд: карточки, постеры и минимальный текст."""

HTML = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>JellyWatchers</title>
<style>
:root{
  color-scheme:dark;--bg:#0b0e14;--side:#10151d;--panel:#151b25;--panel2:#1b232f;
  --line:#28313f;--text:#e8edf5;--muted:#8e9aad;--accent:#f0a828;--accent2:#4cc2ff;
  --good:#54c98a;--radius:14px;--gap:18px;
  --accent-deep:#a86d12;--accent2-deep:#1f6f96;--accent-glow:rgba(240,168,40,.13);
  --nav-active:#3a2c12;--btn-text:#1a1407;
  --heat0:#1b2330;--heat1:#244a5e;--heat2:#2f7fa8;--heat3:#5aa7cb;--heat4:#a8d8ef;
}
html[data-theme="ocean"]{
  --bg:#080f17;--side:#0c1723;--panel:#101e2a;--panel2:#162736;--line:#22384a;
  --text:#e6f2fb;--muted:#93aabd;--accent:#38bdf8;--accent2:#5eead4;--good:#34d399;
  --accent-deep:#0e7490;--accent2-deep:#0f766e;--accent-glow:rgba(56,189,248,.13);
  --nav-active:#0c3346;--btn-text:#04222c;
  --heat0:#14212e;--heat1:#1b3d4c;--heat2:#1d6b7d;--heat3:#2aa1a8;--heat4:#7fd8d0;
}
html[data-theme="mint"]{
  --bg:#0b100e;--side:#101713;--panel:#151e18;--panel2:#1b2720;--line:#2a3a2e;
  --text:#e9f3ea;--muted:#98ac9b;--accent:#7ed957;--accent2:#4fd1a5;--good:#8fe388;
  --accent-deep:#3f7d2c;--accent2-deep:#2f8f70;--accent-glow:rgba(126,217,87,.13);
  --nav-active:#263d24;--btn-text:#13210c;
  --heat0:#1a251d;--heat1:#24452e;--heat2:#357a47;--heat3:#5cb56a;--heat4:#a5e6a0;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);
     font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
button,select{font:inherit}
button{cursor:pointer;border:0;border-radius:9px;padding:8px 14px;font-weight:600;
       background:var(--accent);color:var(--btn-text);transition:transform .12s,filter .12s}
button:hover{filter:brightness(1.08)}button:active{transform:translateY(1px)}
button:focus-visible,a:focus-visible,select:focus-visible{outline:2px solid var(--accent2);outline-offset:2px}
a{color:inherit;text-decoration:none}

/* sidebar */
.side{position:fixed;inset:0 auto 0 0;width:212px;background:var(--side);
      border-right:1px solid var(--line);display:flex;flex-direction:column;padding:22px 14px;z-index:5}
.brand{font-size:15px;font-weight:800;letter-spacing:2px;color:var(--accent);padding:0 10px 22px}
.brand span{display:block;font-size:10px;letter-spacing:1.6px;color:var(--muted);font-weight:500;margin-top:3px}
.nav{display:flex;flex-direction:column;gap:4px}
.nav a{padding:10px 12px;border-radius:9px;color:var(--muted);font-size:13px;font-weight:600;
       display:flex;align-items:center;gap:10px;transition:background .15s,color .15s}
.nav a:hover{background:var(--panel2);color:var(--text)}
.nav a.active{background:linear-gradient(90deg,var(--nav-active),var(--panel));color:var(--accent)}
.nav a i{width:18px;text-align:center;font-style:normal;font-size:15px}
.nav-btn{display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:9px;
  background:none;color:var(--muted);font-size:13px;font-weight:600;text-align:left;margin-top:8px}
.nav-btn:hover{background:var(--panel2);color:var(--text);filter:none}
.nav-btn i{width:18px;text-align:center;font-style:normal;font-size:15px}
.nav-more{display:none}
.side-foot{margin-top:auto;padding:12px 10px;border-top:1px solid var(--line);
           color:var(--muted);font-size:11px;line-height:1.6}
.side-foot .side-ver{display:block;margin-top:6px;color:var(--dim);font-size:10px;letter-spacing:.2px}

/* content */
.main{margin-left:212px;padding:0 28px 60px;max-width:1640px}
.topbar{position:sticky;top:0;z-index:4;display:flex;align-items:center;gap:14px;
        padding:16px 0;border-bottom:1px solid var(--line);background:var(--bg);
        margin-bottom:24px;backdrop-filter:blur(8px)}
.topbar h1{font-size:20px;margin:0;font-weight:700}
.topbar .status{color:var(--muted);font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.topbar-filters{display:flex;align-items:center;gap:14px}
.refresh-btn{padding:7px 10px;font-size:16px;min-width:36px;line-height:1}
.refresh-btn.spin{animation:jw-spin .6s linear}
@keyframes jw-spin{to{transform:rotate(360deg)}}
.spacer{flex:1}
.iconbtn{background:var(--panel2);color:var(--text);border:1px solid var(--line);padding:7px 11px}
.iconbtn:hover{filter:brightness(1.15)}
.settings-wrap{position:relative}
.settings{position:absolute;right:0;top:calc(100% + 8px);z-index:20;width:250px;background:var(--panel);
  border:1px solid var(--line);border-radius:12px;padding:12px;box-shadow:0 14px 34px rgba(0,0,0,.5)}
.settings-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:6px}
.settings-head b{font-size:13px}
.linkbtn{background:none;color:var(--accent2);padding:0;font-size:12px;font-weight:600}
.linkbtn:hover{filter:none;text-decoration:underline}
.toggle{display:flex;align-items:center;gap:8px;padding:5px 2px;font-size:13px;cursor:pointer}
.toggle input{accent-color:var(--accent)}
.backup-row{display:flex;align-items:center;gap:10px;margin:6px 0}
.backup-row select{flex:1;padding:5px 8px;font-size:12px}
.settings-note{color:var(--muted);font-size:11px;line-height:1.5;display:block}
a.settings-note{color:var(--accent2);margin-top:4px}
.settings-modal{width:min(720px,96vw)}
.mobile-page-settings{display:none}
.theme-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-top:10px}
.theme-opt{display:block;padding:0;border:2px solid var(--line);background:var(--panel2);
  border-radius:12px;overflow:hidden;text-align:left;transition:border-color .15s,transform .12s}
.theme-opt:hover{transform:translateY(-2px);border-color:var(--muted)}
.theme-opt.on{border-color:var(--accent);box-shadow:0 0 0 2px var(--accent-glow)}
.tp{display:grid;grid-template-columns:26px 1fr;height:78px;background:var(--tp-bg);color:var(--tp-text)}
.tp-side{background:var(--tp-side);border-right:1px solid var(--tp-line);padding:7px 5px;
  display:flex;flex-direction:column;gap:5px}
.tp-side b{font-size:6px;color:var(--tp-accent);letter-spacing:1px}
.tp-side i{display:block;height:5px;border-radius:2px;background:var(--tp-line)}
.tp-side i:first-of-type{background:var(--tp-accent)}
.tp-main{padding:7px;min-width:0;display:flex;flex-direction:column;gap:5px}
.tp-top{display:flex;align-items:center;justify-content:space-between;gap:4px}
.tp-top b{font-size:6px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tp-top .m{font-size:6px;color:var(--tp-muted)}
.tp-top em{width:14px;height:5px;border-radius:3px;background:var(--tp-accent);flex:none}
.tp-cards{display:grid;grid-template-columns:1fr 1fr;gap:4px}
.tp-cards span{height:18px;border-radius:3px;background:var(--tp-panel);border:1px solid var(--tp-line)}
.tp-bars{display:flex;align-items:end;gap:3px;height:16px}
.tp-bars i{flex:1;background:var(--tp-accent2);border-radius:2px 2px 0 0}
.tp-bars i:nth-child(1){height:55%}.tp-bars i:nth-child(2){height:90%}
.tp-bars i:nth-child(3){height:40%}.tp-bars i:nth-child(4){height:70%}
.theme-cap{display:flex;align-items:center;gap:5px;padding:5px 7px;font-size:11px;
  color:var(--text);background:var(--panel2);border-top:1px solid var(--line)}
.theme-cap .dot{width:7px;height:7px;border-radius:50%;flex:none}
.theme-cap b{margin-left:auto;color:var(--accent)}
.theme-hint{font-size:11px;color:var(--muted);margin-top:6px}
.rule-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:10px}
.rule-field{background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:10px}
.rule-field label{display:block;font-size:11px;color:var(--muted);margin-bottom:6px}
.rule-field input,.rule-field select{width:100%;padding:6px 8px;background:var(--panel);color:var(--text);
  border:1px solid var(--line);border-radius:7px;font:inherit}
.rule-lists{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}
.rule-list{background:var(--panel2);border:1px solid var(--line);border-radius:10px;
  padding:10px;max-height:156px;overflow:auto}
.rule-list h4{margin:0 0 8px;font-size:11px;text-transform:uppercase;letter-spacing:.8px;color:var(--muted)}
.rule-list label{display:flex;align-items:center;gap:7px;padding:3px 2px;font-size:12px;cursor:pointer}
.rule-list input{accent-color:var(--accent)}
.rule-actions{display:flex;align-items:center;gap:10px;margin-top:12px;flex-wrap:wrap}
.rule-status{font-size:11px;color:var(--muted)}
.rule-items{margin-top:12px;background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:10px}
.rule-items h4{margin:0 0 8px;font-size:11px;text-transform:uppercase;letter-spacing:.8px;color:var(--muted)}
.rule-item-row{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:4px 2px;font-size:12px}
.rule-item-row .sub{color:var(--muted);font-size:10px}
@media(max-width:600px){.rule-grid,.rule-lists{grid-template-columns:1fr}}
.actor-photo{position:relative;border-radius:6px;overflow:hidden;
  background:linear-gradient(145deg,var(--panel2),var(--line));display:grid;place-items:center;
  color:var(--muted);font-weight:800}
.actor-photo img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.actor-photo img.miss{display:none}
.actor-badge{position:absolute;right:4px;top:4px;padding:1px 5px;border-radius:7px;
  background:rgba(0,0,0,.62);color:#fff;font-size:9px;line-height:13px;white-space:nowrap}
.actor-strip,.title-strip{display:flex;gap:10px;overflow-x:auto;padding:2px 2px 9px;scroll-snap-type:x proximity;
  scrollbar-width:thin;scrollbar-color:var(--line) transparent}
.actor-strip::-webkit-scrollbar,.title-strip::-webkit-scrollbar{height:6px}
.actor-strip::-webkit-scrollbar-thumb,.title-strip::-webkit-scrollbar-thumb{background:var(--line);border-radius:3px}
.strip-shell{position:relative}
.strip-shell:before,.strip-shell:after{content:"";position:absolute;top:0;bottom:9px;width:38px;
  pointer-events:none;z-index:2;opacity:0;transition:opacity .18s}
.strip-shell:before{left:0;background:linear-gradient(90deg,var(--panel),transparent)}
.strip-shell:after{right:0;background:linear-gradient(270deg,var(--panel),transparent)}
.strip-shell.can-left:before,.strip-shell.can-right:after{opacity:1}
.strip-arrow{position:absolute;top:58px;z-index:3;width:26px;height:26px;padding:0;
  border:1px solid var(--line);border-radius:50%;background:var(--panel2);color:var(--text);
  display:grid;place-items:center;font-size:17px;line-height:1;cursor:pointer;
  opacity:0;pointer-events:none;transition:opacity .18s}
.strip-arrow.left{left:4px}
.strip-arrow.right{right:4px}
.strip-shell.can-left .strip-arrow.left,.strip-shell.can-right .strip-arrow.right{opacity:1;pointer-events:auto}
.actor-card,.title-card{flex:0 0 86px;height:167px;scroll-snap-align:start;cursor:pointer;
  display:flex;flex-direction:column;gap:4px}
.actor-card .actor-photo{width:86px;height:116px;border-radius:8px;font-size:22px}
.actor-card .actor-name,.title-card .tc-name{font-size:11px;line-height:14px;height:28px;text-align:center;
  white-space:normal;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.actor-card .actor-name{font-weight:600}
.actor-card .actor-meta{height:15px;line-height:15px;text-align:center;color:var(--accent);
  font-size:11px;white-space:nowrap}
.title-card .mini{position:relative;width:86px;height:116px;border-radius:8px;overflow:hidden;
  background:linear-gradient(145deg,var(--panel2),var(--side));display:grid;place-items:center;
  color:var(--line);font-weight:800;font-size:26px}
.title-card .mini img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.title-card .mini img.miss{display:none}
.title-card .mini .badge-miss{left:4px;right:4px;top:4px;padding:2px 3px;font-size:8px;
  letter-spacing:0;text-align:center;white-space:normal;line-height:1.15}
.title-card .tc-name{font-weight:600}
.title-card .tc-meta{height:15px;line-height:15px;text-align:center;color:var(--muted);
  font-size:11px;white-space:nowrap}
.alias-form{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
.alias-form select{flex:1;min-width:180px}
.alias-groups{margin-top:10px;display:flex;flex-direction:column;gap:6px}
.alias-group{background:var(--panel);border:1px solid var(--line);border-radius:8px;
  padding:7px 10px;font-size:12px;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.alias-group b{color:var(--accent)}
.alias-group .names{color:var(--muted);flex:1;min-width:160px}
.dup-banner{width:100%;margin:10px 0 8px;padding:8px 10px;border:1px solid var(--accent);
  border-radius:9px;background:var(--panel2);color:var(--accent);font-size:12px;text-align:left}
.actors-page{display:none;margin-left:212px;padding:26px 30px 60px;max-width:1240px}
body.actors-page-on .side,body.actors-page-on .main{display:none}
body.actors-page-on .actors-page{display:block}
.server-page{display:none;margin-left:212px;padding:26px 30px 60px;max-width:1240px}
body.server-page-on .side,body.server-page-on .main{display:none}
body.server-page-on .server-page{display:block}
.library-page{display:none;margin-left:212px;padding:26px 30px 60px;max-width:1440px}
body.library-page-on .side,body.library-page-on .main{display:none}
body.library-page-on .library-page{display:block}
.lib-summary{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 14px}
.lib-chip{display:inline-flex;align-items:center;gap:6px;background:var(--panel);border:1px solid var(--line);
  color:var(--muted);border-radius:18px;padding:6px 11px;font-size:12px;font-weight:600}
.lib-chip b{color:var(--text);font-weight:700}
.lib-chip:hover{border-color:var(--accent);filter:none}
.lib-chip.active{border-color:var(--accent);background:var(--panel2);color:var(--text)}
.lib-toolbar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;background:var(--panel);
  border:1px solid var(--line);border-radius:12px;padding:10px;margin-bottom:14px}
.lib-toolbar input[type=search]{flex:1 1 220px;min-width:160px;background:var(--panel2);color:var(--text);
  border:1px solid var(--line);border-radius:8px;padding:8px 10px;font-size:12px;outline:none}
.lib-toolbar input[type=search]:focus{border-color:var(--accent)}
.lib-toolbar select{font-size:12px;padding:7px 9px;max-width:190px}
.lib-hint{color:var(--muted);font-size:11px;margin:-4px 0 12px}
.lib-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:16px}
.lib-card{cursor:pointer;min-width:0}
.lib-card .poster{position:relative;aspect-ratio:2/3;border-radius:11px;overflow:hidden;background:var(--panel2);
  border:1px solid var(--line);transition:transform .15s,border-color .15s}
.lib-card:hover .poster{transform:translateY(-3px);border-color:var(--accent)}
.lib-card .poster img{width:100%;height:100%;object-fit:cover;display:block}
.lib-card .poster img.miss{visibility:hidden}
.lib-card.deleted{opacity:.62}
.lib-card.deleted .poster{filter:grayscale(.45)}
.lib-card .lib-watch{position:absolute;left:7px;bottom:7px;right:7px;padding:3px 7px;border-radius:6px;
  font-size:9px;font-weight:700;background:rgba(6,10,16,.82);color:#dbe4ef;white-space:nowrap;
  overflow:hidden;text-overflow:ellipsis}
.lib-card .lib-watch.unwatched{color:#b6c0ce}
.lib-card .lib-watch.watched{color:#8fe3ad}
.lib-card .lib-progress{position:absolute;right:7px;bottom:29px;padding:2px 6px;border-radius:6px;
  background:rgba(6,10,16,.82);color:#ffd98a;font-size:9px;font-weight:700}
.lib-card .lib-name{font-size:12px;font-weight:700;line-height:1.3;margin-top:7px;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.lib-card .lib-meta{font-size:10px;color:var(--muted);margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lib-card.excluded .poster{opacity:.72}
.lib-badge-excl{position:absolute;top:7px;left:7px;z-index:2;padding:3px 7px;border-radius:6px;
  font-size:8px;font-weight:800;letter-spacing:.4px;background:#3d1f18;color:#ffb9a6;max-width:70%;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lib-section{margin-top:20px}
.lib-section h3{font-size:14px;margin:0 0 9px}
.lib-people{display:flex;gap:8px;flex-wrap:wrap}
.lib-person{display:flex;align-items:center;gap:8px;background:var(--panel2);border:1px solid var(--line);
  border-radius:10px;padding:6px 9px;font-size:11px}
.lib-person img{width:30px;height:30px;border-radius:50%;object-fit:cover;background:var(--panel)}
.lib-person .role{color:var(--muted);font-size:10px}
.lib-watchers{display:flex;flex-direction:column;gap:6px}
.lib-watcher{display:flex;align-items:center;justify-content:space-between;gap:10px;background:var(--panel2);
  border:1px solid var(--line);border-radius:10px;padding:8px 10px;font-size:12px}
.lib-watcher .sub{color:var(--muted);font-size:10px}
.lib-season{border:1px solid var(--line);border-radius:12px;overflow:hidden;margin-bottom:12px;background:var(--panel2)}
.lib-season-head{padding:9px 12px;background:var(--panel);border-bottom:1px solid var(--line);
  font-weight:700;font-size:13px}
.lib-episode{display:grid;grid-template-columns:52px minmax(0,1fr) auto;gap:10px;align-items:center;
  padding:8px 12px;border-bottom:1px solid var(--line);font-size:12px}
.lib-episode:last-child{border-bottom:0}
.lib-episode .num{color:var(--muted);font-size:11px;font-variant-numeric:tabular-nums}
.lib-episode .who{color:var(--muted);font-size:10px;text-align:right;white-space:nowrap}
.lib-episode .who.seen{color:#8fe3ad}
.server-kv{display:flex;align-items:center;justify-content:space-between;gap:14px;
  padding:10px 0;border-bottom:1px solid var(--line);font-size:12px}
.server-kv:last-child{border-bottom:0;padding-bottom:0}
.server-kv span{color:var(--muted)}
.server-kv b{font-weight:600;text-align:right;word-break:break-word}
.server-sub{font-size:11px;color:var(--muted);margin-top:3px;line-height:1.35}
.server-lib{display:flex;align-items:flex-start;justify-content:space-between;gap:14px;
  padding:10px 0;border-bottom:1px solid var(--line);font-size:12px}
.server-lib:last-child{border-bottom:0;padding-bottom:0}
.server-lib .path{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:10px;
  color:var(--muted);word-break:break-all;margin-top:3px}
.server-errors{margin-top:16px;color:#fca5a5;font-size:11px;line-height:1.5}
.server-vol{display:grid;grid-template-columns:minmax(120px,.8fr) 150px 1fr;gap:14px;align-items:center}
.server-vol .bar{height:9px;border-radius:5px;background:var(--panel2);overflow:hidden}
.server-vol .bar i{display:block;height:100%;border-radius:5px;
  background:linear-gradient(90deg,var(--accent),var(--accent2))}
.server-vol .bar i.warn{background:linear-gradient(90deg,#f59e0b,#ef4444)}
@media(max-width:640px){
  .server-vol{grid-template-columns:1fr auto;gap:5px 10px}
  .server-vol .bar{grid-column:1/-1}
}
.lib-tabs{display:inline-flex;gap:2px;background:var(--panel2);border:1px solid var(--line);
  border-radius:10px;padding:3px;margin-bottom:16px}
.lib-tab{background:transparent;color:var(--muted);border:0;border-radius:7px;
  padding:7px 14px;font-size:13px;font-weight:600}
.lib-tab:hover{filter:none;color:var(--text)}
.lib-tab.active{background:var(--panel);color:var(--text);box-shadow:0 1px 3px rgba(0,0,0,.35)}
.keeper-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin-bottom:14px}
.keeper-card{background:linear-gradient(145deg,var(--panel),var(--panel2));border:1px solid var(--line);
  border-radius:12px;padding:14px 16px;min-width:0}
.keeper-card .k-label{font-size:10px;text-transform:uppercase;letter-spacing:.8px;color:var(--muted);font-weight:700}
.keeper-card .k-value{font-size:22px;font-weight:800;margin-top:5px;font-variant-numeric:tabular-nums}
.keeper-card .k-sub{font-size:11px;color:var(--muted);margin-top:4px}
.keeper-settings{background:var(--panel);border:1px solid var(--line);border-radius:12px;
  padding:12px;margin-bottom:14px;display:flex;gap:14px;align-items:flex-end;flex-wrap:wrap}
.keeper-settings label{display:flex;flex-direction:column;gap:5px;font-size:11px;color:var(--muted)}
.keeper-settings label.inline{flex-direction:row;align-items:center;gap:7px;color:var(--text);font-size:12px}
.keeper-settings input[type=number]{width:100px;background:var(--panel2);color:var(--text);
  border:1px solid var(--line);border-radius:8px;padding:7px 9px;font-size:12px;outline:none}
.keeper-settings input[type=number]:focus{border-color:var(--accent)}
.keeper-settings input[type=checkbox]{accent-color:var(--accent);width:15px;height:15px}
.keeper-list{display:flex;flex-direction:column;gap:10px}
.keeper-row{display:grid;grid-template-columns:56px minmax(0,1fr) auto;gap:12px;align-items:center;
  background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:10px 12px}
.keeper-row .poster{width:56px;aspect-ratio:2/3;border-radius:7px;overflow:hidden;
  background:var(--panel2);border:1px solid var(--line)}
.keeper-row .poster img{width:100%;height:100%;object-fit:cover;display:block}
.keeper-row .poster img.miss{visibility:hidden}
.keeper-row .k-main{min-width:0}
.keeper-row .k-title{font-size:13px;font-weight:700;line-height:1.3;display:flex;align-items:center;gap:7px;flex-wrap:wrap}
.keeper-row .k-meta{font-size:10px;color:var(--muted);margin-top:3px}
.keeper-row .k-reason{font-size:11px;color:var(--text);margin-top:5px;line-height:1.35}
.keeper-row .k-extra{font-size:10px;color:var(--muted);margin-top:3px}
.keeper-row .k-side{display:flex;flex-direction:column;align-items:flex-end;gap:7px;text-align:right}
.keeper-row .k-size{font-size:14px;font-weight:800;font-variant-numeric:tabular-nums;white-space:nowrap}
.keeper-row .k-size small{display:block;font-size:9px;font-weight:600;color:var(--muted);text-transform:uppercase;letter-spacing:.5px}
.keeper-row .k-action{padding:5px 10px;font-size:11px;white-space:nowrap}
.keeper-tag{display:inline-block;font-size:9px;font-weight:700;border-radius:6px;padding:2px 6px;
  background:var(--panel2);border:1px solid var(--line);color:var(--muted);white-space:nowrap}
.keeper-tag.ballast{color:#ffb9a6;border-color:#6b3429;background:#3d1f18}
.keeper-tag.one_watcher{color:#ffc86b;border-color:#6b4d18;background:#41300f}
.keeper-tag.duplicates{color:#93c5fd;border-color:#2f4f7a;background:#172b45}
.keeper-category-hint{background:var(--panel2);border:1px solid var(--line);border-left:3px solid var(--accent);
  border-radius:9px;padding:10px 12px;font-size:11px;color:var(--muted);line-height:1.5;margin:-2px 0 12px}
.keeper-category-hint b{color:var(--text)}
.ap-head{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:18px}
.ap-head h1{font-size:24px;margin:0}
.ap-head .spacer{flex:1}
.ap-note{color:var(--muted);font-size:12px}
.ap-toolbar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;background:var(--panel);
  border:1px solid var(--line);border-radius:12px;padding:12px;margin-bottom:16px}
.ap-toolbar select{padding:6px 9px;font-size:12px}
.dup-group{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px;margin-bottom:14px}
.dup-group-head{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.dup-group-head h2{font-size:15px;margin:0}
.dup-count{font-size:11px;color:var(--muted);border:1px solid var(--line);border-radius:10px;padding:2px 8px}
.dup-conf{font-size:11px;font-weight:700;border:1px solid transparent;border-radius:10px;padding:2px 8px;white-space:nowrap}
.dup-conf.high{background:#153321;color:#7ce0a1;border-color:#2a5c3e}
.dup-conf.medium{background:#41300f;color:#ffc86b;border-color:#6b4d18}
.dup-conf.low{background:#3d1f18;color:#ffb9a6;border-color:#6b3429}
.dup-reasons{display:flex;gap:6px;flex-wrap:wrap;margin:-2px 0 12px}
.dup-reasons span{font-size:10px;color:var(--muted);border:1px solid var(--line);border-radius:8px;padding:2px 7px}
.dup-cards{display:grid;grid-template-columns:repeat(auto-fill,160px);gap:12px}
.dup-card{border:1px solid var(--line);border-radius:10px;padding:10px;background:var(--panel2);
  display:flex;flex-direction:column;gap:8px}
.dup-card.primary{border-color:var(--accent)}
.dup-card img{width:100%;aspect-ratio:2/3;object-fit:cover;border-radius:7px;background:var(--panel)}
.dup-card img.miss{opacity:.3}
.dup-card .nm{font-size:12px;font-weight:600;line-height:1.3}
.dup-card .idline{font-size:10px;color:var(--muted);word-break:break-all}
.dup-card .duptitles{font-size:10px;line-height:1.45;color:var(--muted);overflow-wrap:anywhere}
.dup-card .duptitles-empty{color:var(--dim);font-style:italic}
.dup-card .duptitles b{color:var(--text);font-weight:600}
.dup-card details.duptitles summary{cursor:pointer}
.dup-card .duptitles-more{color:var(--accent);font-weight:700;white-space:nowrap}
.dup-card .duptitles-list{margin-top:5px;padding-top:5px;border-top:1px solid var(--line);
  display:flex;flex-direction:column;gap:2px;max-height:120px;overflow:auto}
.dup-card label{display:flex;align-items:center;gap:6px;font-size:11px;color:var(--muted)}
.dup-card label input{accent-color:var(--accent)}
.dup-actions{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}
.ignored-list{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}
.ignored-chip{display:inline-flex;align-items:center;gap:6px;background:var(--panel2);
  border:1px solid var(--line);border-radius:16px;padding:4px 8px;font-size:11px}
.ignored-chip button{padding:0 4px;font-size:11px;background:none;color:var(--accent2)}
@media(max-width:600px){
  .actors-page{margin-left:0;padding:20px 14px 90px}
  .server-page{margin-left:0;padding:20px 14px 40px}
  .library-page{margin-left:0;padding:20px 14px 90px}
  .lib-grid{grid-template-columns:repeat(auto-fill,minmax(105px,1fr));gap:11px}
  .lib-toolbar{padding:8px}
  .lib-toolbar input[type=search]{flex-basis:100%}
  .lib-toolbar select{flex:1 1 calc(50% - 4px);max-width:none;min-width:0}
  .lib-chip{font-size:11px;padding:5px 9px}
  .lib-tabs{display:flex;width:100%}
  .lib-tab{flex:1}
  .keeper-cards{grid-template-columns:1fr 1fr;gap:9px}
  .keeper-row{grid-template-columns:46px minmax(0,1fr);gap:10px;padding:9px}
  .keeper-row .poster{width:46px}
  .keeper-row .k-side{grid-column:1/-1;flex-direction:row;align-items:center;justify-content:space-between;
    text-align:left;border-top:1px solid var(--line);padding-top:8px}
  .keeper-row .k-size{font-size:13px}
  .keeper-row .k-size small{display:inline;margin-left:4px}
  .keeper-settings label{flex:1 1 100%}
  .keeper-settings input[type=number]{width:100%}
  .dup-cards{grid-template-columns:repeat(auto-fill,minmax(120px,1fr))}
}
.backup-table{width:100%;border-collapse:collapse;margin-top:12px;font-size:12px}
.backup-table th{color:var(--muted);font-size:10px;text-transform:uppercase;letter-spacing:.8px;
  text-align:left;padding:6px 8px;border-bottom:1px solid var(--line)}
.backup-table td{padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:middle}
.backup-table td.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11px}
.backup-table .trash{background:none;color:var(--muted);padding:4px 6px;font-size:14px}
.backup-table .trash:hover{color:#ffb9a6;filter:none}
select{background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:8px;padding:7px 10px}
.seg{display:inline-flex;align-items:center;gap:2px;background:var(--panel2);
     border:1px solid var(--line);border-radius:10px;padding:3px}
.seg button{background:transparent;color:var(--muted);border:0;border-radius:7px;
            padding:5px 11px;font-size:12px;font-weight:600}
.seg button:hover{filter:none;color:var(--text)}
.seg button:active{transform:none}
.seg button.on{background:var(--panel);color:var(--text);box-shadow:0 1px 3px rgba(0,0,0,.35)}section{scroll-margin-top:80px;margin-bottom:34px}
.sec-head{display:flex;align-items:baseline;gap:12px;margin-bottom:14px}
.sec-head h2{font-size:17px;margin:0;font-weight:700}
.sec-head small{color:var(--muted);font-size:12px}

/* hero */
.hero{display:grid;grid-template-columns:repeat(auto-fit,minmax(168px,1fr));gap:var(--gap);margin-bottom:22px}
.stat{background:linear-gradient(145deg,var(--panel),var(--panel2));border:1px solid var(--line);
      border-radius:var(--radius);padding:16px 18px;position:relative;overflow:hidden}
.stat:after{content:"";position:absolute;right:-20px;top:-20px;width:90px;height:90px;
            background:radial-gradient(circle,var(--accent-glow),transparent 70%)}
.stat .k{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:1px}
.stat .v{font-size:29px;font-weight:800;margin-top:6px;letter-spacing:-1px}
.stat .v small{font-size:13px;color:var(--muted);font-weight:500;letter-spacing:0}
.stat .note{font-size:10px;color:var(--muted);margin-top:5px;line-height:1.25;
            overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.grid2{display:grid;grid-template-columns:1.6fr 1fr;gap:var(--gap)}
.grid2.single{grid-template-columns:1fr}
.grid2>*,.grid-pair>section{min-width:0}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:18px}

/* chart */
.chart{display:flex;align-items:flex-end;justify-content:center;gap:8px;height:190px;padding-top:10px;overflow-x:auto;overflow-y:hidden}
.chart .col{flex:1 1 0;min-width:26px;max-width:130px;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;gap:6px}
.chart .barwrap{flex:1;min-height:0;width:100%;display:flex;align-items:flex-end;justify-content:center}
.chart .bar{width:100%;max-width:56px;border-radius:6px 6px 3px 3px;
            background:linear-gradient(180deg,var(--accent),var(--accent-deep));min-height:3px;transition:filter .15s}
.chart .col:hover .bar{filter:brightness(1.25)}
.chart .lbl{font-size:10px;color:var(--muted);white-space:nowrap}
.chart.week{height:190px}
#weekdaysPanel{display:flex;flex-direction:column}
#weekdaysPanel .chart.week{flex:1 1 auto;height:auto;min-height:190px}
.chart.month-chart{height:140px}
.chart.month-chart .bar{background:linear-gradient(180deg,var(--accent2),var(--accent2-deep))}
/* календарь-дневник */
.cal-nav{display:flex;align-items:center;gap:6px;margin-left:auto}
.cal-btn,.cal-today{border:1px solid var(--line);background:var(--panel2);color:var(--text);
  border-radius:8px;height:28px;padding:0 9px;font:inherit;font-size:12px;cursor:pointer;line-height:1}
.cal-btn{width:28px;padding:0;font-size:17px}
.cal-btn:hover,.cal-today:hover{border-color:var(--accent);color:var(--accent)}
.cal-today:disabled{opacity:.45;cursor:default}
.cal-month-title{font-size:17px;font-weight:700;margin:2px 0 10px}
.cal-weekdays,.cal-month{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px}
.cal-weekdays{margin-bottom:5px}
.cal-weekdays span{text-align:center;font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.cal-day{position:relative;display:flex;flex-direction:column;align-items:flex-start;justify-content:space-between;
  min-height:44px;padding:5px 6px;border:1px solid var(--line);border-radius:8px;background:var(--panel2);
  color:var(--text);font:inherit;text-align:left;cursor:default;transition:transform .12s,border-color .12s,filter .12s}
.cal-day.empty{border-color:transparent;background:transparent;pointer-events:none}
.cal-day.has{cursor:pointer}
.cal-day.has:hover{border-color:var(--accent);filter:brightness(1.12);transform:translateY(-1px)}
.cal-day[data-level="1"]{background:var(--heat1)}
.cal-day[data-level="2"]{background:var(--heat2)}
.cal-day[data-level="3"]{background:var(--heat3)}
.cal-day[data-level="4"]{background:var(--heat4)}
.cal-day.today{border-color:var(--accent);box-shadow:0 0 0 1px var(--accent) inset}
.cal-dnum{font-size:11px;font-weight:600;color:var(--text);opacity:.9;line-height:1}
.cal-dcount{font-size:15px;font-weight:700;color:var(--text);line-height:1;font-variant-numeric:tabular-nums}
.cal-day:not(.has) .cal-dcount{visibility:hidden}
.cal-day[data-level="3"] .cal-dnum,.cal-day[data-level="4"] .cal-dnum,
.cal-day[data-level="3"] .cal-dcount,.cal-day[data-level="4"] .cal-dcount{color:#08131c}
.cal-dots{display:flex;gap:3px;min-height:5px;align-items:center}
.cal-dot{width:5px;height:5px;border-radius:50%;display:block;box-shadow:0 0 0 1px rgba(0,0,0,.25)}
.cal-summary{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-top:12px}
.cal-stat{background:var(--panel2);border:1px solid var(--line);border-radius:9px;padding:7px 9px;min-width:0}
.cal-stat .k{font-size:9px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cal-stat .v{font-size:14px;font-weight:700;margin-top:2px;white-space:nowrap;overflow:hidden;
  text-overflow:ellipsis;font-variant-numeric:tabular-nums}
.cal-stat .s{font-size:9px;color:var(--muted);margin-top:1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.day-list{display:flex;flex-direction:column;gap:8px;margin-top:14px}
.day-row{display:grid;grid-template-columns:42px minmax(0,1fr) auto;gap:10px;align-items:center;
  padding:8px;border:1px solid var(--line);border-radius:10px;background:var(--panel2);cursor:pointer}
.day-row:hover{border-color:var(--accent)}
.day-poster{width:42px;height:58px;border-radius:6px;overflow:hidden;position:relative;background:var(--panel);
  display:flex;align-items:center;justify-content:center;font-weight:700;color:var(--muted);flex:none}
.day-poster img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.day-name{font-size:13px;font-weight:600;line-height:1.25;overflow:hidden;text-overflow:ellipsis;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.day-sub{font-size:11px;color:var(--muted);margin-top:4px;display:flex;flex-wrap:wrap;gap:4px 8px}
.day-side{font-size:11px;color:var(--muted);text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.day-side .pct{display:block;color:var(--accent);font-weight:600}
@media(max-width:560px){.cal-summary{grid-template-columns:repeat(2,1fr)}}
.chart.week .col{max-width:160px}
.chart.week .bar{max-width:84px}
.chart-note{color:var(--muted);font-size:11px;margin-top:8px}
.chart .val{font-size:10px;color:var(--text);font-variant-numeric:tabular-nums}
.lib-list{display:flex;flex-direction:column;gap:12px}
.lib-row{display:grid;grid-template-columns:minmax(120px,.8fr) 150px 1fr;align-items:center;gap:14px}
.lib-name{font-size:13px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.lib-bar{height:9px;border-radius:5px;background:var(--panel2);overflow:hidden}
.lib-bar i{display:block;height:100%;border-radius:5px;
  background:linear-gradient(90deg,var(--accent),var(--accent2))}
.lib-meta{color:var(--muted);font-size:11px;white-space:nowrap;text-align:left;font-variant-numeric:tabular-nums}
.genre-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(132px,1fr));gap:8px}
.genre-card{display:flex;flex-direction:column;justify-content:space-between;min-width:0;height:64px;
  padding:8px 9px;border:1px solid var(--line);border-radius:9px;background:var(--panel2);
  cursor:pointer;transition:border-color .15s,transform .15s}
.genre-card:hover{border-color:var(--accent);transform:translateY(-1px)}
.genre-top{display:flex;align-items:baseline;justify-content:space-between;gap:6px;min-width:0}
.genre-name{font-size:12px;font-weight:650;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.genre-share{font-size:10px;color:var(--accent);font-variant-numeric:tabular-nums;flex:none}
.genre-meta{font-size:10px;color:var(--muted);white-space:nowrap;overflow:hidden;
  text-overflow:ellipsis;margin-top:2px}
.genre-bar{height:3px;border-radius:2px;background:var(--panel);overflow:hidden;margin-top:6px}
.genre-bar i{display:block;height:100%;border-radius:2px;
  background:linear-gradient(90deg,var(--accent),var(--accent2))}
#genresPanel .more{margin:0;padding:0;border:0;background:none;color:var(--accent);
  font-size:12px;line-height:1.2}
.grid-pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(430px,100%),1fr));gap:var(--gap)}
.grid-pair>section{margin-bottom:0}
.sec-head.sub{margin-bottom:10px}
.sec-head.sub h3{font-size:12px;margin:0;font-weight:700;color:var(--muted);
  text-transform:uppercase;letter-spacing:1.1px}
.sec-head.sub small{margin-left:8px}
.sec-head.sub h3.link{cursor:pointer}
.sec-head.sub h3.link:hover{color:var(--text);text-decoration:underline}
.toggle.inline{display:inline-flex;align-items:center;gap:7px;font-size:12px;
  color:var(--muted);cursor:pointer;white-space:nowrap}
.toggle.inline input{accent-color:var(--accent)}
.client-cols{display:grid;grid-template-columns:1fr 1fr;gap:26px}
.client-list{display:flex;flex-direction:column;gap:10px}
.client-row{display:grid;grid-template-columns:140px 1fr 84px;gap:10px;align-items:center;font-size:12px}
.client-row .n{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.client-row .bar{height:7px;border-radius:4px;background:var(--panel2);overflow:hidden}
.client-row .bar i{display:block;height:100%;border-radius:4px;
  background:linear-gradient(90deg,var(--accent2),var(--accent2-deep))}
.client-row .m{color:var(--muted);font-size:11px;white-space:nowrap;font-variant-numeric:tabular-nums}
/* годовой отчёт */
.wrapped{background:linear-gradient(135deg,var(--panel2),var(--panel) 60%);border:1px solid var(--line);
         border-radius:var(--radius);padding:22px;display:grid;gap:18px}
.wrapped .year{font-size:44px;font-weight:800;letter-spacing:3px;line-height:1;
               background:linear-gradient(90deg,var(--accent2),var(--accent));
               -webkit-background-clip:text;background-clip:text;color:transparent}
.wrapped .nums{display:flex;gap:30px;flex-wrap:wrap;margin-top:12px;color:var(--muted);font-size:12px}
.wrapped .nums b{display:block;color:var(--text);font-size:22px;font-variant-numeric:tabular-nums}
.wrapped .wnote{color:var(--muted);font-size:11px;margin-top:8px}
.wrapped .cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:14px}
.wrapped .wcard{background:rgba(255,255,255,.04);border:1px solid var(--line);
                border-radius:10px;padding:14px 16px}
.wrapped .wcard h3{margin:0 0 8px;font-size:11px;letter-spacing:.7px;text-transform:uppercase;
                   color:var(--muted);font-weight:600}
.wrapped .wrow{display:flex;justify-content:space-between;gap:12px;font-size:13px;padding:4px 0}
.wrapped .wrow span:last-child{color:var(--muted);font-variant-numeric:tabular-nums;white-space:nowrap}
.wrapped .wname{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
@media (max-width:640px){.wrapped .year{font-size:34px}}
@media (max-width:760px){.client-cols{grid-template-columns:1fr}}
@media (max-width:900px){.client-row{grid-template-columns:100px 1fr 78px}}
@media (max-width:640px){.lib-row{grid-template-columns:1fr auto;gap:6px 10px}
  .lib-meta{grid-row:2;grid-column:1/-1}.lib-bar{display:none}}
.donut-wrap{display:flex;align-items:center;gap:24px;flex-wrap:wrap}
.panel[data-block="quality"]{display:flex;flex-direction:column}
.panel[data-block="quality"] .donut-wrap{flex:1;justify-content:center}
.donut{width:132px;height:132px;border-radius:50%;flex:none;
       background:conic-gradient(var(--good) 0 70%,var(--accent) 70% 100%);position:relative}
.donut:after{content:"";position:absolute;inset:22px;border-radius:50%;background:var(--panel)}
.donut b{position:absolute;inset:0;display:grid;place-items:center;z-index:1;font-size:24px}
.legend{display:flex;flex-direction:column;gap:10px;color:var(--muted);font-size:13px}
.legend i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:7px}
.legend-note{color:var(--muted);font-size:12px;border-top:1px solid var(--line);padding-top:9px;margin-top:2px}
.overview{color:var(--muted);font-size:13px;line-height:1.6;max-width:820px;margin:0 0 20px}
.meta-line{color:var(--muted);font-size:12px;margin:0 0 14px;display:flex;gap:10px;flex-wrap:wrap}
.meta-line a{color:var(--accent2)}

/* live cards */
.live-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(310px,100%),1fr));gap:var(--gap)}
.live-card{position:relative;overflow:hidden;border-radius:var(--radius);border:1px solid var(--line);
           min-height:132px;background:var(--panel2)}
.live-card .bg{position:absolute;inset:0;background-size:contain;background-position:right center;
               background-repeat:no-repeat;filter:saturate(1.05) brightness(.68)}
.live-card .bg:after{content:"";position:absolute;inset:0;
                     background:linear-gradient(90deg,rgba(11,14,20,.97) 0%,rgba(11,14,20,.86) 38%,rgba(11,14,20,.22) 100%)}
.live-card.paused .bg{filter:saturate(.55) brightness(.45)}
.live-card .body{position:relative;display:flex;gap:12px;padding:14px;align-items:center}
.live-card .poster-wrap{position:relative;flex:none}
.live-card img.poster{width:76px;height:104px;object-fit:cover;border-radius:8px;flex:none;
                      background:linear-gradient(145deg,var(--panel2),var(--panel))}
.live-card .live-state{position:absolute;left:6px;top:6px;z-index:2;width:22px;height:22px;
                       display:grid;place-items:center;border-radius:6px;font-size:11px;
                       background:rgba(6,9,14,.86);border:1px solid rgba(255,255,255,.14);color:var(--text)}
.live-card .live-state.paused{color:#ffc86b}
.live-card .t{font-weight:700;font-size:14px;line-height:1.3}
.live-card .t.sub{font-weight:600;font-size:13px;margin-top:2px}
.live-card .ep{color:#c2cbd9;font-size:11px;letter-spacing:.5px;margin-top:2px}
.live-card .m{color:#c2cbd9;font-size:11px;margin-top:7px;display:flex;gap:8px;flex-wrap:wrap}
.live-card .live-progress{margin-top:8px;display:flex;justify-content:space-between;align-items:center;
                         gap:8px;color:#c2cbd9;font-size:11px;font-variant-numeric:tabular-nums}
.live-card .live-progress b{color:var(--text);font-weight:700}
.progress{position:absolute;left:0;right:0;bottom:0;height:5px;background:rgba(255,255,255,.14)}
.progress i{display:block;height:100%;background:linear-gradient(90deg,var(--accent),var(--accent2));
            transition:width .5s ease}
.live-card.paused .progress i{background:#ffc86b}
.empty{padding:26px;text-align:center;color:var(--muted);background:var(--panel);
       border:1px dashed var(--line);border-radius:var(--radius)}

/* posters */
.poster-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(132px,100%),1fr));gap:14px}
.pcard{position:relative;aspect-ratio:2/3;border-radius:11px;overflow:hidden;cursor:pointer;
       background:linear-gradient(145deg,var(--panel2),var(--side));border:1px solid var(--line);
       transition:transform .15s,border-color .15s}
.pcard:hover{transform:translateY(-3px);border-color:var(--accent)}
.pcard img{width:100%;height:100%;object-fit:cover;position:relative}
.pcard img.miss{display:none}
.pcard .ph{position:absolute;inset:0;display:grid;place-items:center;font-size:46px;
           font-weight:800;color:var(--line);letter-spacing:-2px}
.pcard .shade{position:absolute;inset:auto 0 0 0;padding:26px 9px 9px;
              background:linear-gradient(transparent,rgba(0,0,0,.88))}
.pcard .t{font-size:11px;font-weight:700;line-height:1.25;display:-webkit-box;
          -webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.pcard .s{font-size:10px;color:#cfd7e3;margin-top:3px;white-space:nowrap}
.pcard .s.role{white-space:normal;color:#ffd98a;line-height:1.25;display:-webkit-box;
               -webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.badge-miss{position:absolute;top:7px;right:7px;z-index:2;padding:3px 7px;border-radius:6px;
            background:rgba(20,10,8,.86);border:1px solid #8a4132;color:#ffb9a6;font-size:9px;
            font-weight:700;letter-spacing:.2px;white-space:nowrap}
.tag.miss{background:#3d1f18;color:#ffb9a6}
.tag.seg{background:#1d2b3a;color:#9fd4ff}
.tag.incomplete{background:#3a2f14;color:#ffd98a}
.seg-list{padding:2px 14px 10px;color:var(--muted);font-size:11px;background:var(--panel2);
          display:flex;gap:12px;flex-wrap:wrap}

/* user cards */
.user-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:14px}
.ucard{display:flex;align-items:center;gap:12px;background:var(--panel);border:1px solid var(--line);
       border-radius:12px;padding:13px;cursor:pointer;transition:border-color .15s}
.ucard:hover{border-color:var(--accent)}
.avatar{width:44px;height:44px;border-radius:50%;flex:none;position:relative;
        background:linear-gradient(145deg,var(--panel2),var(--line));display:grid;place-items:center;
        font-weight:700;color:var(--accent);overflow:hidden}
.avatar img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.avatar img.miss{display:none}
.ucard .n{font-weight:700}.ucard .s{color:var(--muted);font-size:11px;margin-top:2px}

/* history */
.hist{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden}
.hrow{display:grid;grid-template-columns:46px minmax(180px,2fr) minmax(110px,1fr) 86px 110px 88px;
      align-items:center;gap:12px;padding:9px 14px;border-bottom:1px solid var(--line);cursor:pointer}
.session-row.with-user{grid-template-columns:minmax(180px,2.4fr) minmax(90px,1fr) 90px minmax(120px,1.6fr)}
.session-row.without-user{grid-template-columns:minmax(180px,2.4fr) 90px minmax(120px,1.6fr)}
@media (max-width:900px){
  .session-row.with-user{grid-template-columns:minmax(120px,2fr) 80px 70px minmax(90px,1.2fr)}
  .session-row.without-user{grid-template-columns:minmax(120px,2fr) 70px minmax(90px,1.2fr)}
}
@media (max-width:600px){
  .session-row.with-user,.session-row.without-user{grid-template-columns:1fr 70px;gap:8px}
  .session-row .s-user,.session-row .s-place{display:none}
}
.hrow:last-child{border-bottom:0}
.hrow:hover{background:var(--panel2)}
.hhead{color:var(--muted);font-size:10px;text-transform:uppercase;letter-spacing:.8px;cursor:default}
.hrow img.mini{width:32px;height:46px;object-fit:cover;border-radius:4px;background:var(--panel2)}
.hrow .name{font-size:12px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hrow .sub{font-size:10px;color:var(--muted)}
.filters{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:0 0 14px}
.fchip{position:relative}
.fchip summary{list-style:none;cursor:pointer;padding:6px 11px;border:1px solid var(--line);
               border-radius:8px;background:var(--panel);font-size:12px;color:var(--muted)}
.fchip summary::-webkit-details-marker{display:none}
.fchip[open] summary{color:var(--text);border-color:var(--accent)}
.fmenu{position:absolute;z-index:6;margin-top:6px;min-width:210px;max-height:280px;overflow:auto;
       background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 12px;
       box-shadow:0 14px 34px rgba(0,0,0,.45)}
.fmenu .toggle{white-space:nowrap;margin:3px 0}
.fmenu .empty{padding:8px;border:0;background:none}
.filters .fchip:nth-child(n+3) .fmenu{right:0;left:auto}
.tag{display:inline-block;padding:2px 8px;border-radius:20px;font-size:10px;
     background:#20303f;color:#9fd4ff;white-space:nowrap}
.tag.tr{background:#41300f;color:#ffc86b}
.tag.direct{background:#153321;color:#7ce0a1}
.tag.playing{background:#153321;color:#7ce0a1}
.tag.paused{background:#41300f;color:#ffc86b}
.more{display:block;margin:14px auto 0;background:transparent;color:var(--accent);
      border:1px solid var(--line)}

/* modal */
.overlay{position:fixed;inset:0;background:rgba(4,6,10,.78);display:flex;align-items:center;
         justify-content:center;z-index:20;padding:20px}
.modal{width:min(1100px,96vw);max-height:90vh;overflow:auto;background:var(--panel);
       border:1px solid var(--line);border-radius:18px;box-shadow:0 24px 80px rgba(0,0,0,.5)}
.mhero{height:280px;background-size:cover;background-position:center;position:relative}
.mhero:after{content:"";position:absolute;inset:0;
  background:linear-gradient(180deg,rgba(21,27,37,0) 42%,rgba(21,27,37,.5) 70%,var(--panel) 97%)}
.modal.backdrop .mhero{height:480px}
.modal.backdrop .mhero:after{background:linear-gradient(180deg,
  rgba(21,27,37,0) 28%,rgba(21,27,37,.3) 48%,rgba(21,27,37,.75) 66%,
  rgba(21,27,37,.96) 82%,var(--panel) 92%)}
.modal.backdrop .mbody{margin-top:-250px}
.modal.user .mhero{display:none}
.modal.user .mbody{margin-top:0;padding-top:18px}
.mavatar{width:42px;height:42px;border-radius:50%;object-fit:cover;vertical-align:middle;
  margin-right:12px;background:var(--panel2)}
.mbody{padding:0 24px 28px;position:relative;margin-top:-46px}
.mbody h2{font-size:22px;margin:0 0 4px}
.mclose{position:absolute;top:14px;right:16px;background:rgba(0,0,0,.55);color:#fff;font-size:22px;
        width:36px;height:36px;border-radius:50%;padding:0;z-index:2}
.mstats{display:flex;flex-wrap:wrap;gap:12px 26px;margin:16px 0 22px;color:var(--muted);font-size:12px}
.mstats b{display:block;color:var(--text);font-size:20px}
.mstats .mnote{display:block;font-size:10px;color:var(--muted);margin-top:2px;white-space:nowrap}
.taste-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:0 0 22px}
.taste-box{background:var(--panel2);border:1px solid var(--line);border-radius:12px;padding:12px 14px;min-width:0}
.taste-title{font-size:12px;font-weight:650;color:var(--text);margin-bottom:9px}
.taste-row{display:grid;grid-template-columns:minmax(70px,120px) minmax(0,1fr) 42px;gap:8px;
  align-items:center;padding:3px 0;font-size:11px}
.taste-name{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--muted)}
.taste-bar{height:6px;border-radius:4px;background:var(--panel);overflow:hidden}
.taste-bar i{display:block;height:100%;border-radius:4px;background:var(--accent)}
.taste-val{text-align:right;color:var(--accent);font-variant-numeric:tabular-nums}
@media(max-width:700px){.taste-grid{grid-template-columns:1fr}}
.hidden{display:none!important}
/* нижняя шторка «Ещё» на мобильных */
.sheet-overlay{align-items:flex-end;padding:0}
.sheet{width:min(440px,100%);background:var(--panel);border:1px solid var(--line);border-bottom:0;
  border-radius:18px 18px 0 0;padding:14px 14px calc(14px + env(safe-area-inset-bottom));
  box-shadow:0 -12px 40px rgba(0,0,0,.45);animation:sheet-in .18s ease-out}
@keyframes sheet-in{from{transform:translateY(16px);opacity:.6}to{transform:none;opacity:1}}
.sheet-head{display:flex;align-items:center;justify-content:space-between;padding:2px 6px 10px}
.sheet-head b{font-size:15px}
.sheet-close{width:34px;height:34px;padding:0;border-radius:50%;background:var(--panel2);color:var(--text);
  border:1px solid var(--line);font-size:20px;line-height:1;font-weight:400}
.sheet a,.sheet-link{display:flex;align-items:center;gap:12px;width:100%;padding:13px 12px;border-radius:11px;
  background:none;color:var(--text);font-size:14px;font-weight:600;text-align:left}
.sheet a:hover,.sheet-link:hover{background:var(--panel2);filter:none}
.sheet a i,.sheet-link i{width:20px;text-align:center;font-style:normal;font-size:17px;color:var(--muted)}
@media(max-width:900px){
  .side{position:static;width:auto;height:auto;flex-direction:row;align-items:center;padding:10px;overflow:auto}
  .brand{padding:0 12px 0 4px}.brand span{display:none}.nav{flex-direction:row}
  .side-foot{display:none}.main{margin-left:0;padding:0 14px 40px}
  .grid2{grid-template-columns:1fr}.hrow{grid-template-columns:40px 1fr 70px}
  .hrow>*:nth-child(3),.hrow>*:nth-child(5),.hrow>*:nth-child(6){display:none}
  .chart{justify-content:flex-start}
  .topbar{flex-wrap:wrap;gap:8px}
  .topbar .status{flex-basis:100%;order:5}
}
@media(max-width:600px){
  .stat .v{font-size:24px}
  .wrapped .cols{grid-template-columns:minmax(0,1fr)}
  .wrapped .wcard,.wrapped .wname{min-width:0}
  .hrow{grid-template-columns:32px minmax(0,1fr) 64px;gap:8px}
  .hrow>*{min-width:0}
  /* на узких экранах меню становится нижней панелью: 5 пунктов, остальное — в шторке «Ещё» */
  .side{position:fixed;top:auto;bottom:0;left:0;right:0;width:auto;
        flex-direction:row;align-items:center;justify-content:space-around;
        padding:6px 4px calc(6px + env(safe-area-inset-bottom));overflow:visible;
        border-top:1px solid var(--line);border-right:0;z-index:10;
        box-shadow:0 -6px 24px rgba(0,0,0,.22)}
  .brand,.side-foot{display:none}
  .nav{flex:1;flex-direction:row;justify-content:space-around;gap:0}
  .nav a,.nav-btn{flex:1;flex-direction:column;gap:2px;padding:4px 1px;margin:0;
                  min-height:46px;justify-content:center;
                  font-size:10px;line-height:1.2;text-align:center;white-space:nowrap}
  .nav a i,.nav-btn i{width:auto;font-size:18px}
  .nav a.active,.nav-btn.active{background:linear-gradient(180deg,var(--nav-active),var(--panel));color:var(--accent)}
  .nav-secondary,.nav-settings{display:none!important}
  .nav-more{display:flex!important}
  .main{padding-bottom:calc(92px + env(safe-area-inset-bottom))}
  .topbar{display:grid;grid-template-columns:minmax(0,1fr) auto;
          grid-template-areas:"title refresh" "filters filters" "meta meta";
          gap:8px 10px;padding:10px 0 8px;margin-bottom:16px;align-items:center}
  .topbar h1{grid-area:title;font-size:20px;min-width:0}
  .topbar .spacer{display:none}
  .topbar .status,.topbar .settings-wrap{display:none}
  .mobile-page-settings{display:block}
  .topbar .status.err{display:block;grid-area:meta;order:0;white-space:normal;
                      font-size:11px;line-height:1.35;color:#fca5a5}
  .topbar-filters{grid-area:filters;display:flex;gap:8px;min-width:0}
  .topbar-filters select{flex:1 1 0;min-width:0;width:100%;padding:8px 26px 8px 10px;
                         font-size:12px;border-radius:10px;background-color:var(--panel2)}
  .refresh-btn{grid-area:refresh;width:38px;height:38px;padding:0;display:flex;align-items:center;
               justify-content:center;font-size:19px;border-radius:11px}
  .sec-head{flex-wrap:wrap}
  .toggle.inline{white-space:normal;font-size:11px}
  .fchip:not([open]) .fmenu{display:none}
  .filters{display:grid;grid-template-columns:1fr 1fr;gap:8px}
  .fchip{width:100%}
  .fchip summary{width:100%;text-align:center}
  .fmenu{left:0;right:auto;min-width:0;width:max-content;max-width:calc(100vw - 28px)}
  .fchip:nth-child(even) .fmenu{left:auto;right:0}
  /* «Смотрят больше всего»: те же 2:3, но в три ряда по ширине экрана */
  #top .poster-grid{grid-template-columns:repeat(auto-fill,minmax(min(88px,100%),1fr));gap:8px}
  #top .pcard{border-radius:8px}
  #top .pcard .ph{font-size:30px}
  #top .pcard .shade{padding:18px 6px 6px}
  #top .pcard .t{font-size:9px;line-height:1.2}
  #top .pcard .s{font-size:8px;margin-top:2px}
  #top .badge-miss{top:4px;right:4px;padding:2px 4px;font-size:8px}
}
</style>
<script>try{document.documentElement.dataset.theme=localStorage.getItem('jw_theme_v1')||'amber'}catch(e){}</script>
</head>
<body>
<aside class="side">
  <div class="brand">JELLYWATCHERS<span>медиастатистика</span></div>
  <nav class="nav">
    <a href="#live" class="active nav-primary" data-block="live"><i>▶</i> Сейчас</a>
    <a href="#overview" class="nav-primary"><i>◫</i> Обзор</a>
    <a href="#top" class="nav-primary" data-block="top"><i>★</i> Контент</a>
    <a href="/library" class="nav-secondary"><i>▤</i> Медиатека</a>
    <a href="#wrapped" class="nav-secondary" data-block="wrapped"><i>✦</i> Итоги</a>
    <a href="#people" class="nav-secondary" data-block="people"><i>◉</i> Люди</a>
    <a href="/actors" id="actorsNav" class="nav-secondary"><i>◍</i> Актёры</a>
    <a href="/server" class="nav-secondary"><i>▣</i> Сервер</a>
    <a href="#history" class="nav-primary" data-block="history"><i>≡</i> История</a>
    <button class="nav-btn nav-more" onclick="openMore()"><i>⋯</i> Ещё</button>
    <button class="nav-btn nav-settings" onclick="openSettings()"><i>⚙</i> Настройки</button>
  </nav>
  <div class="side-foot">Jellyfin<br><span id="sideInfo">—</span><span class="side-ver" id="appVersion"></span></div>
</aside>

<main class="main">
  <div class="topbar">
    <h1>Обзор</h1>
    <span class="status" id="status">загрузка…</span>
    <span class="status" id="serviceSince"></span>
    <span class="spacer"></span>
    <div class="topbar-filters">
      <select id="globalUser" aria-label="Пользователь" onchange="setGlobalUser()">
        <option value="">Все пользователи</option>
      </select>
      <select id="period" aria-label="Период" onchange="changePeriod()">
        <option value="" selected>Вся история</option>
        <option value="90">90 дней</option>
        <option value="30">30 дней</option>
        <option value="7">7 дней</option>
      </select>
    </div>
    <button class="iconbtn refresh-btn" id="refreshBtn" onclick="manualRefresh()" aria-label="Обновить" title="Обновить">↻</button>
    <div class="settings-wrap">
      <button class="iconbtn" onclick="toggleSettings(event)" aria-label="Настройки страницы" title="Настройки страницы">⚙ Настройки страницы</button>
      <div class="settings hidden" id="settings">
        <div class="settings-head"><b>Блоки на главной</b><button class="linkbtn" onclick="resetBlocks()">Сбросить</button></div>
        <div id="blockToggles"></div>
      </div>
    </div>
  </div>

  <section id="live" data-block="live">
    <div class="sec-head"><h2>Сейчас играет</h2><small>в реальном времени</small></div>
    <div class="live-grid" id="liveGrid"></div>
  </section>

  <section id="overview">
    <div class="hero" id="stats"></div>
    <div class="grid2">
      <div class="panel" data-block="activity">
        <div class="sec-head"><h2>Активность</h2><small>часы просмотра</small></div>
        <div class="chart" id="chart"></div>
        <div class="sec-head sub" style="margin-top:16px"><h3>Просмотров в месяц</h3></div>
        <div class="chart month-chart" id="monthChart"></div>
      </div>
      <div class="panel" data-block="quality">
        <div class="sec-head"><h2>Качество</h2><small>как смотрели</small></div>
        <div class="donut-wrap">
          <div class="donut" id="donut"><b>0%</b></div>
          <div class="legend" id="legend"></div>
        </div>
      </div>
    </div>
  </section>

  <div class="grid-pair">
    <section class="panel" id="weekdaysPanel" data-block="weekdays">
      <div class="sec-head"><h2>Самые популярные дни</h2><small>просмотры по дням недели</small></div>
      <div class="chart week" id="weekChart"></div>
      <div class="chart-note" id="weekNote"></div>
    </section>

    <section class="panel" id="calendarPanel" data-block="calendar">
      <div class="sec-head"><h2>Календарь-дневник</h2><small id="calendarSub">активность по дням</small>
        <div class="cal-nav">
          <button class="cal-btn" id="calPrev" type="button" aria-label="Предыдущий месяц">‹</button>
          <button class="cal-today" id="calToday" type="button">Сегодня</button>
          <button class="cal-btn" id="calNext" type="button" aria-label="Следующий месяц">›</button>
        </div>
      </div>
      <div id="calendar"></div>
    </section>
  </div>

  <div class="grid-pair">
    <section class="panel" id="librariesPanel" data-block="libraries">
      <div class="sec-head"><h2>Библиотеки</h2><small>часы и просмотры по разделам</small></div>
      <div class="lib-list" id="libList"></div>
    </section>

    <section class="panel" id="genresPanel" data-block="genres">
      <div class="sec-head"><h2>Жанры</h2><small>по количеству просмотров</small>
        <span class="spacer"></span>
        <button class="more hidden" id="genreMore" onclick="toggleGenres()"></button>
      </div>
      <div class="genre-grid" id="genreList"></div>
    </section>
  </div>

  <section class="panel" id="clientsPanel" data-block="clients">
    <div class="sec-head"><h2>Клиенты и устройства</h2><small>чем и с чего смотрели</small></div>
    <div class="client-cols">
      <div>
        <div class="sec-head sub"><h3>Приложения</h3></div>
        <div class="client-list" id="clientList"></div>
      </div>
      <div>
        <div class="sec-head sub"><h3>Устройства</h3></div>
        <div class="client-list" id="deviceList"></div>
      </div>
    </div>
  </section>

  <section class="panel" id="actorsPanel" data-block="actors">
    <div class="sec-head"><h2>Актёры</h2><small>топ 20 · по числу тайтлов</small></div>
    <button class="dup-banner hidden" id="dupBanner" onclick="location.href='/actors'"></button>
    <div class="strip-shell"><div class="actor-strip" id="actorList"></div></div>
  </section>

  <section id="top" data-block="top">
    <div class="sec-head"><h2>Смотрят больше всего</h2><small>постеры и часы</small>
      <span class="spacer"></span>
      <label class="toggle inline"><input type="checkbox" class="show-deleted" onchange="setShowDeleted(this.checked)"> показывать удалённые</label>
    </div>
    <div class="sec-head sub"><h3 class="link" onclick="showAll('movie')" title="Открыть весь список">Фильмы →</h3></div>
    <div class="poster-grid" id="topMovies"></div>
    <div class="sec-head sub" style="margin-top:22px"><h3 class="link" onclick="showAll('series')" title="Открыть весь список">Сериалы →</h3>
      <small>эпизоды и сезоны суммируются по сериалу</small></div>
    <div class="poster-grid" id="topSeries"></div>
  </section>

  <section id="wrapped" data-block="wrapped">
    <div class="sec-head"><h2>Годовой отчёт</h2><small>итоги года</small>
      <span class="spacer"></span>
      <select id="wrappedYear" onchange="loadWrapped()" aria-label="Год"></select>
    </div>
    <div class="wrapped" id="wrappedBody"></div>
  </section>

  <section id="people" data-block="people">
    <div class="sec-head"><h2>Люди</h2><small>активность пользователей</small></div>
    <div class="user-grid" id="userGrid"></div>
  </section>

  <section id="history" data-block="history">
    <div class="sec-head"><h2>История</h2><small>что и когда смотрели</small></div>
    <div class="filters" id="histFilters">
      <details class="fchip" data-group="users"><summary>Пользователи</summary><div class="fmenu" id="filterUsers"></div></details>
      <details class="fchip" data-group="types"><summary>Тип</summary><div class="fmenu" id="filterTypes"></div></details>
      <details class="fchip" data-group="devices"><summary>Устройство</summary><div class="fmenu" id="filterDevices"></div></details>
      <button class="linkbtn" onclick="resetHistoryFilters()">Сбросить</button>
    </div>
    <div class="hist">
      <div class="hrow hhead"><span></span><span>Контент</span><span>Кто</span><span>Время</span>
        <span>Как</span><span>Источник</span></div>
      <div id="histRows"></div>
    </div>
    <button class="more" id="moreBtn" onclick="toggleHistory()">Показать ещё</button>
  </section>
</main>

<div class="library-page" id="libraryPage">
  <div class="ap-head">
    <h1>Медиатека</h1>
    <span class="ap-note" id="libUpdated">—</span>
    <span class="spacer"></span>
    <button class="linkbtn" onclick="location.href='/'">← На главную</button>
  </div>
  <div class="lib-tabs">
    <button class="lib-tab active" id="libTabLibrary" onclick="setLibraryTab('library')">Медиатека</button>
    <button class="lib-tab" id="libTabKeeper" onclick="setLibraryTab('keeper')">Хранитель</button>
  </div>
  <div id="libLibraryPane">
    <div class="lib-summary" id="libSummary"></div>
    <div class="lib-toolbar">
      <input type="search" id="libSearch" placeholder="Поиск по названию…" oninput="libSearchInput()" aria-label="Поиск по медиатеке">
      <select id="libUser" onchange="loadLibrary()" aria-label="Пользователь"><option value="">Все пользователи</option></select>
      <select id="libType" onchange="loadLibrary()" aria-label="Тип">
        <option value="">Фильмы и сериалы</option><option value="movie">Фильмы</option><option value="series">Сериалы</option>
      </select>
      <select id="libLibrary" onchange="loadLibrary()" aria-label="Библиотека"><option value="">Все библиотеки</option></select>
      <select id="libGenre" onchange="loadLibrary()" aria-label="Жанр"><option value="">Все жанры</option></select>
      <select id="libYear" onchange="loadLibrary()" aria-label="Год"><option value="">Все годы</option></select>
      <select id="libSort" onchange="loadLibrary()" aria-label="Сортировка">
        <option value="recent">Сначала новые</option>
        <option value="title">По названию</option>
        <option value="year">По году</option>
        <option value="duration">По длительности</option>
        <option value="last_played">По последнему просмотру</option>
        <option value="viewers">По числу зрителей</option>
      </select>
    </div>
    <div class="lib-hint" id="libHint"></div>
    <div class="lib-grid" id="libGrid"></div>
    <div class="empty hidden" id="libEmpty">Ничего не найдено</div>
  </div>
  <div id="libKeeperPane" class="hidden">
    <div class="keeper-cards" id="keeperCards"></div>
    <div class="lib-summary" id="keeperCategories"></div>
    <div class="lib-toolbar">
      <input type="search" id="keeperSearch" placeholder="Поиск по названию или причине…" oninput="keeperSearchInput()" aria-label="Поиск по кандидатам">
      <select id="keeperLibrary" onchange="loadKeeper()" aria-label="Библиотека"><option value="">Все библиотеки</option></select>
      <select id="keeperMinSize" onchange="loadKeeper()" aria-label="Минимальный размер">
        <option value="0">Любой размер</option>
        <option value="1073741824">от 1 ГБ</option>
        <option value="5368709120">от 5 ГБ</option>
        <option value="10737418240">от 10 ГБ</option>
        <option value="21474836480">от 20 ГБ</option>
      </select>
      <select id="keeperSort" onchange="loadKeeper()" aria-label="Сортировка">
        <option value="size">Сначала крупные</option>
        <option value="name">По названию</option>
        <option value="watchers">По зрителям</option>
        <option value="last_played">По последнему просмотру</option>
      </select>
      <button class="linkbtn" onclick="toggleKeeperSettings()">Настройки</button>
    </div>
    <div class="keeper-settings hidden" id="keeperSettings">
      <label>Балласт: без просмотров дольше, дн.
        <input type="number" id="keeperBallastDays" min="1" max="3650" value="180">
      </label>
      <label>Один зритель: не смотрел дольше, дн.
        <input type="number" id="keeperOneDays" min="1" max="3650" value="180">
      </label>
      <label class="inline"><input type="checkbox" id="keeperInclude4k" checked> Учитывать 4K-дубли</label>
      <button class="linkbtn" onclick="saveKeeperSettings()">Сохранить</button>
      <span class="ap-note" id="keeperSettingsStatus"></span>
    </div>
    <div class="lib-hint" id="keeperHint"></div>
    <div class="keeper-category-hint hidden" id="keeperCategoryHint"></div>
    <div class="keeper-list" id="keeperList"></div>
    <div class="empty hidden" id="keeperEmpty">Ничего не найдено</div>
  </div>
</div>

<div class="actors-page" id="actorsPage">
  <div class="ap-head">
    <h1>Актёры и дубли</h1>
    <span class="ap-note" id="dupScanInfo">—</span>
    <span class="spacer"></span>
    <button class="linkbtn" onclick="location.href='/'">← На главную</button>
  </div>
  <div class="ap-toolbar">
    <span class="ap-note">Автопроверка:</span>
    <select id="dupInterval" aria-label="Периодичность проверки" onchange="setScanInterval()">
      <option value="1">раз в час</option>
      <option value="24">раз в сутки</option>
      <option value="72">раз в 3 дня</option>
      <option value="168">раз в неделю</option>
    </select>
    <button class="linkbtn" onclick="scanDuplicates()">Проверить сейчас</button>
    <span class="ap-note" id="dupStatus"></span>
  </div>
  <div id="dupGroups"></div>
  <button class="more hidden" id="dupMore" onclick="toggleDups()"></button>
  <div class="sec-head sub" style="margin-top:22px"><h3>Объединённые пары</h3></div>
  <div class="alias-groups" id="actorAliases"></div>
  <div class="sec-head sub" style="margin-top:22px"><h3>Не учитываются</h3></div>
  <div class="settings-note">Эти персоны скрыты из топа и из поиска дублей — например, когда в одном тайтле русское и английское имя записаны отдельными персонами.</div>
  <div class="ignored-list" id="ignoredPeople"></div>
</div>

<div class="server-page" id="serverPage">
  <div class="ap-head">
    <h1>Сервер</h1>
    <span class="ap-note" id="serverUpdated">—</span>
    <span class="spacer"></span>
    <button class="linkbtn" onclick="location.href='/'">← На главную</button>
  </div>
  <div class="hero" id="serverCards"></div>
  <div class="grid-pair">
    <section class="panel">
      <div class="sec-head"><h2>Хранилище</h2><small>занято и свободно</small></div>
      <div class="lib-list" id="serverVolumes"></div>
    </section>
    <section class="panel">
      <div class="sec-head"><h2>Jellyfin</h2><small>сервер и сервис</small></div>
      <div id="serverJellyfin"></div>
    </section>
  </div>
  <section class="panel" style="margin-top:var(--gap)">
    <div class="sec-head"><h2>Разделы медиатеки</h2><small>папки на дисках</small></div>
    <div id="serverLibraries"></div>
  </section>
  <div class="server-errors hidden" id="serverErrors"></div>
</div>

<div class="overlay hidden" id="overlay">
  <div class="modal">
    <div class="mhero" id="mhero"></div>
    <button class="mclose" onclick="closeDetail()" aria-label="Закрыть">×</button>
    <div class="mbody">
      <h2 id="mtitle"></h2>
      <div class="mstats" id="mstats"></div>
      <div id="mcontent"></div>
    </div>
  </div>
</div>

<div class="overlay hidden" id="listOverlay">
  <div class="modal">
    <button class="mclose" onclick="closeList()" aria-label="Закрыть">×</button>
    <div class="mbody" style="padding:22px 24px 28px;margin-top:0">
      <div class="sec-head"><h2 id="listTitle"></h2><span class="spacer"></span>
        <label class="toggle inline"><input type="checkbox" class="show-deleted" onchange="setShowDeleted(this.checked)"> показывать удалённые</label>
      </div>
      <div class="poster-grid" id="listBody"></div>
    </div>
  </div>
</div>

<div class="overlay sheet-overlay hidden" id="moreOverlay">
  <div class="sheet more-sheet">
    <div class="sheet-head"><b>Ещё</b><button class="sheet-close" onclick="closeMore()" aria-label="Закрыть">×</button></div>
    <a href="#wrapped" onclick="closeMore()"><i>✦</i> Итоги</a>
    <a href="#people" onclick="closeMore()"><i>◉</i> Люди</a>
    <a href="/actors"><i>◍</i> Актёры</a>
    <a href="/library"><i>▤</i> Медиатека</a>
    <a href="/server"><i>▣</i> Сервер</a>
    <button class="sheet-link" onclick="openSettingsFromMore()"><i>⚙</i> Настройки</button>
  </div>
</div>

<div class="overlay hidden" id="settingsOverlay">
  <div class="modal settings-modal">
    <button class="mclose" onclick="closeSettings()" aria-label="Закрыть">×</button>
    <div class="mbody" style="padding:22px 24px 28px;margin-top:0">
      <h2>Настройки</h2>
      <section id="accountSection" class="hidden">
        <div class="sec-head sub" style="margin-top:18px"><h3>Аккаунт дашборда</h3></div>
        <div class="settings-note">Вы вошли как <b id="accountUser"></b></div>
        <div class="rule-grid">
          <div class="rule-field"><label for="currentPassword">Текущий пароль</label>
            <input id="currentPassword" type="password" autocomplete="current-password"></div>
          <div class="rule-field"><label for="newPassword">Новый пароль</label>
            <input id="newPassword" type="password" autocomplete="new-password" placeholder="Не короче 6 символов"></div>
          <div class="rule-field"><label for="newPassword2">Повторите пароль</label>
            <input id="newPassword2" type="password" autocomplete="new-password"></div>
        </div>
        <div class="rule-actions">
          <button class="linkbtn" onclick="changeDashboardPassword()">Сменить пароль</button>
          <button class="linkbtn" onclick="logoutDashboard()">Выйти</button>
          <span class="rule-status" id="passwordStatus"></span>
        </div>
      </section>
      <div class="sec-head sub" style="margin-top:18px"><h3>Язык интерфейса</h3></div>
      <div class="rule-grid">
        <div class="rule-field"><label for="langSelect">Язык</label>
          <select id="langSelect" onchange="setLanguage(this.value)">
            <option value="auto">Авто</option>
            <option value="ru">Русский</option>
            <option value="en">English</option>
          </select></div>
      </div>
      <div class="settings-note" id="langStatus" style="margin-top:8px">…</div>
      <div class="sec-head sub" style="margin-top:18px"><h3>Тема оформления</h3></div>
      <div class="theme-grid" id="themeGrid"></div>
      <div class="theme-hint">Выбор сохраняется в этом браузере</div>
      <div class="mobile-page-settings">
        <div class="sec-head sub" style="margin-top:18px"><h3>Блоки на главной</h3>
          <span class="spacer"></span>
          <button class="linkbtn" onclick="resetBlocks()">Сбросить</button>
        </div>
        <div id="modalBlockToggles"></div>
      </div>
      <div class="sec-head sub" style="margin-top:18px"><h3>Пороги и исключения</h3></div>
      <div class="settings-note">Влияет на все блоки: порог «досмотрено», окно объединения сессий, минимальную длительность и скрытые библиотеки/зрители/элементы.</div>
      <div class="rule-grid">
        <div class="rule-field"><label for="ruleComplete">Досмотрено, %</label>
          <input id="ruleComplete" type="number" min="50" max="100" step="1"></div>
        <div class="rule-field"><label for="ruleGap">Окно продолжения, мин</label>
          <input id="ruleGap" type="number" min="1" max="1440" step="1"></div>
        <div class="rule-field"><label for="ruleMin">Минимальный просмотр, сек</label>
          <input id="ruleMin" type="number" min="0" max="3600" step="1"></div>
      </div>
      <div class="rule-lists">
        <div class="rule-list"><h4>Исключить библиотеки</h4><div id="ruleLibraries"></div></div>
        <div class="rule-list"><h4>Исключить пользователей</h4><div id="ruleUsers"></div></div>
      </div>
      <div class="rule-items"><h4>Исключённые элементы</h4><div id="ruleItems"></div></div>
      <div class="rule-actions"><button class="linkbtn" onclick="saveRules()">Сохранить</button>
        <span class="rule-status" id="ruleStatus"></span></div>
      <div class="sec-head sub" style="margin-top:18px"><h3>Синхронизация</h3></div>
      <div class="settings-note">Как часто обновлять медиатеку, «Хранителя» и историю из Jellyfin. Изменение применяется без перезапуска.</div>
      <div class="rule-grid">
        <div class="rule-field"><label for="ruleSyncInterval">Периодичность, мин</label>
          <input id="ruleSyncInterval" type="number" min="1" max="1440" step="1"></div>
      </div>
      <div class="rule-actions"><button class="linkbtn" onclick="saveSyncInterval()">Сохранить</button>
        <span class="rule-status" id="syncStatus"></span></div>
      <div class="sec-head sub" style="margin-top:18px"><h3>Кэш изображений</h3></div>
      <div class="settings-note">Постеры, бэкдропы и аватары перепроверяются в Jellyfin по истечении срока и обновляются, если картинка изменилась.</div>
      <div class="rule-grid">
        <div class="rule-field"><label for="ruleImageDays">Перепроверять раз в, дней</label>
          <input id="ruleImageDays" type="number" min="1" max="365" step="1"></div>
      </div>
      <div class="rule-actions">
        <button class="linkbtn" onclick="saveImageCacheDays()">Сохранить</button>
        <button class="linkbtn" onclick="refreshImageCache()">Обновить кэш изображений</button>
        <span class="rule-status" id="imageCacheStatus"></span>
      </div>
      <div class="sec-head sub" style="margin-top:18px"><h3>Резервные копии</h3></div>
      <div class="backup-row">
        <select id="backupInterval" onchange="saveBackupInterval()" aria-label="Периодичность резервных копий">
          <option value="0">выключены</option>
          <option value="7">каждые 7 дней</option>
          <option value="14">каждые 14 дней</option>
          <option value="30">каждые 30 дней</option>
        </select>
        <button class="linkbtn" onclick="runBackupNow()">сделать сейчас</button>
      </div>
      <div class="settings-note" id="backupInfo">…</div>
      <table class="backup-table">
        <thead><tr><th>Файл</th><th>Дата</th><th>Размер</th><th></th></tr></thead>
        <tbody id="backupRows"></tbody>
      </table>
      <a class="settings-note hidden" id="backupDownload" href="/api/backup/download" download>скачать последнюю копию</a>
      <div class="settings-note" id="settingsVersion" style="margin-top:18px"></div>
    </div>
  </div>
</div>

<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const JW=window.JW_I18N||{lang:'ru',selected:'auto',status:''};
const LANG=JW.lang==='en'?'en':'ru';
let _imgRev=String(JW.image_rev||'0');
function renderAppVersion(){
  const label='JellyWatchers'+(JW.app_version?' v'+JW.app_version:'');
  if($('appVersion'))$('appVersion').textContent=label;
  if($('settingsVersion'))$('settingsVersion').textContent=label;
}
(function(){
  let saved=null;
  try{saved=localStorage.getItem('jw_lang_v1')}catch(e){}
  if(saved==='auto'||saved==='ru'||saved==='en'){
    if(saved!==(JW.selected||'auto')){
      document.cookie='jw_lang='+saved+'; Path=/; Max-Age=31536000; SameSite=Lax';
      location.reload();
    }
  }
})();
function localizeError(code,msg){
  if(LANG==='en'){const e=(JW.errors||{})[code];if(e)return e;}
  return msg||code||'';
}
async function handleAuthError(r){
  if(r.status!==401)return false;
  try{const d=await r.clone().json();if(d&&d.error_code==='auth_required'){location.href='/login';return true;}}catch(e){}
  return false;
}
const api=async p=>{const r=await fetch(p,{cache:'no-store'});if(!r.ok){
  if(await handleAuthError(r))throw new Error('auth_required');
  let msg=p+': '+r.status;
  try{const d=await r.json();if(d&&d.error)msg=localizeError(d.error_code,d.error);}catch(e){}
  throw new Error(msg);
}return r.json()};
const MON=['янв','фев','мар','апр','май','июн','июл','авг','сен','окт','ноя','дек'];
const MONTHS_FULL=['Январь','Февраль','Март','Апрель','Май','Июнь','Июль','Август','Сентябрь','Октябрь','Ноябрь','Декабрь'];
const MONTHS_GEN=['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];
const USER_COLORS=['#e879f9','#60a5fa','#34d399','#fbbf24','#fb7185','#38bdf8','#a78bfa','#f97316'];
const userColor=id=>{let h=0;const s=String(id||'');for(let i=0;i<s.length;i++)h=(h*31+s.charCodeAt(i))>>>0;return USER_COLORS[h%USER_COLORS.length]};
const monthKey=(d=new Date())=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`;
let _calendarMonth=monthKey();
let _calendarData=null;
const day=s=>{s=String(s||'');return s.length===7?`${MON[+s.slice(5,7)-1]} ${s.slice(2,4)}`:s.slice(5,10).replace('-','/')};
const cap=s=>{s=String(s||'');return s?s.charAt(0).toUpperCase()+s.slice(1):''};
const plural=(n,one,few,many)=>{n=Math.abs(Number(n)||0);if(LANG==='en')return n===1?one:few;
  const m10=n%10,m100=n%100;
  return m10===1&&m100!==11?one:(m10>=2&&m10<=4&&(m100<12||m100>14))?few:many};
const WEEKDAY_LABELS=LANG==='en'?['Mon','Tue','Wed','Thu','Fri','Sat','Sun']:['Пн','Вт','Ср','Чт','Пт','Сб','Вс'];
const weekdayLabel=(idx,fallback)=>idx!=null&&WEEKDAY_LABELS[Number(idx)]
  ?WEEKDAY_LABELS[Number(idx)]
  :(LANG==='en'?({'Пн':'Mon','Вт':'Tue','Ср':'Wed','Чт':'Thu','Пт':'Fri','Сб':'Sat','Вс':'Sun'}[fallback]||fallback||''):(fallback||''));
const fmtDate=s=>{const p=String(s||'').split('-');if(p.length!==3)return String(s||'');
  return LANG==='en'?`${p[1]}/${p[2]}/${p[0]}`:`${p[2]}.${p[1]}.${p[0]}`};
const dateRu=s=>{s=String(s||'');if(s.length<10)return '—';
  return LANG==='en'?`${s.slice(5,7)}/${s.slice(8,10)}/${s.slice(2,4)}`:`${s.slice(8,10)}.${s.slice(5,7)}.${s.slice(2,4)}`};
let _showDeleted=false;
try{_showDeleted=localStorage.getItem('jw_show_deleted')==='1'}catch(e){}
let _userShowDeleted=true;
function setShowDeleted(on){
  _showDeleted=on;
  try{localStorage.setItem('jw_show_deleted',on?'1':'0')}catch(e){}
  syncDeletedChecks();
  renderTopLists();
  renderTitleList();
}
function syncDeletedChecks(){document.querySelectorAll('.show-deleted').forEach(cb=>{cb.checked=_showDeleted})}
function setUserShowDeleted(on){
  _userShowDeleted=on;
  syncUserDeletedChecks();
  renderUserTitles();
}
function syncUserDeletedChecks(){document.querySelectorAll('.user-show-deleted').forEach(cb=>{cb.checked=_userShowDeleted})}

/* Цветовые темы: миниатюры в настройках, выбор хранится в браузере. */
const THEMES=[
  {id:'amber',name:'Янтарь',c:{bg:'#0b0e14',side:'#10151d',panel:'#151b25',panel2:'#1b232f',
    line:'#28313f',text:'#e8edf5',muted:'#8e9aad',accent:'#f0a828',accent2:'#4cc2ff'}},
  {id:'ocean',name:'Океан',c:{bg:'#080f17',side:'#0c1723',panel:'#101e2a',panel2:'#162736',
    line:'#22384a',text:'#e6f2fb',muted:'#93aabd',accent:'#38bdf8',accent2:'#5eead4'}},
  {id:'mint',name:'Мята',c:{bg:'#0b100e',side:'#101713',panel:'#151e18',panel2:'#1b2720',
    line:'#2a3a2e',text:'#e9f3ea',muted:'#98ac9b',accent:'#7ed957',accent2:'#4fd1a5'}}
];
let _theme='amber';
try{const saved=localStorage.getItem('jw_theme_v1');if(THEMES.some(t=>t.id===saved))_theme=saved}catch(e){}
function themePreview(t){
  const vars=Object.entries(t.c).map(([k,v])=>`--tp-${k}:${v}`).join(';');
  return `<div class="tp" style="${vars}">
    <div class="tp-side"><b>JW</b><i></i><i></i><i></i></div>
    <div class="tp-main">
      <div class="tp-top"><b>Обзор</b><span class="m">2026</span><em></em></div>
      <div class="tp-cards"><span></span><span></span></div>
      <div class="tp-bars"><i></i><i></i><i></i><i></i></div>
    </div></div>`;
}
function renderThemes(){
  const g=$('themeGrid');if(!g)return;
  g.innerHTML=THEMES.map(t=>`<button class="theme-opt${t.id===_theme?' on':''}" type="button"
      onclick="applyTheme('${t.id}')" aria-pressed="${t.id===_theme}" title="${esc(t.name)}">
      ${themePreview(t)}
      <div class="theme-cap"><span class="dot" style="background:${t.c.accent}"></span>${esc(t.name)}${t.id===_theme?'<b>✓</b>':''}</div>
    </button>`).join('');
}
function applyTheme(id){
  const t=THEMES.find(x=>x.id===id)||THEMES[0];
  _theme=t.id;
  document.documentElement.dataset.theme=t.id;
  try{localStorage.setItem('jw_theme_v1',t.id)}catch(e){}
  renderThemes();
}
const clock=s=>{
  s=String(s||'');if(!s)return '';
  const d=new Date(s);
  if(isNaN(d.getTime()))return s.slice(0,16).replace('T',' ');
  return d.toLocaleString(LANG==='en'?'en-US':'ru-RU',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',hour12:false}).replace(',','');
};
const dur=s=>{const n=Math.round(Number(s)||0),h=Math.floor(n/3600),m=Math.floor(n%3600/60);
  return h?`${h}ч ${m}м`:(m?`${m}м`:`${n}с`)};
const playTime=s=>{const n=Math.max(0,Math.round(Number(s)||0)),h=Math.floor(n/3600),m=Math.floor(n%3600/60),sec=n%60;
  return h?`${h}:${String(m).padStart(2,'0')}:${String(sec).padStart(2,'0')}`:`${m}:${String(sec).padStart(2,'0')}`};
const humanHours=v=>{const n=Math.round((Number(v)||0)*60);if(n<=0)return '0 мин';
  const d=Math.floor(n/1440),h=Math.floor(n%1440/60),m=n%60;
  if(d)return `${d} д ${h} ч`;if(h)return m?`${h} ч ${m} мин`:`${h} ч`;return `${m} мин`};
const shortHours=v=>{const n=Math.round((Number(v)||0)*60);if(n<=0)return '0м';
  const d=Math.floor(n/1440),h=Math.floor(n%1440/60),m=n%60;
  if(d)return `${d}д${h?` ${h}ч`:''}`;if(h)return m?`${h}ч ${m}м`:`${h}ч`;return `${m}м`};
const itemImg=(id,w=300,type='Primary')=>`/api/image/item/${encodeURIComponent(id)}?type=${type}&width=${w}&v=${encodeURIComponent(_imgRev)}`;
const userImg=(id,w=96)=>`/api/image/user/${encodeURIComponent(id)}?width=${w}&v=${encodeURIComponent(_imgRev)}`;
const missing='onerror="this.classList.add(\'miss\')"';
const missBadge=r=>r.missing?'<span class="badge-miss" title="Элемент удалён из медиатеки Jellyfin">НЕТ В МЕДИАТЕКЕ</span>':'';
const viewTags=r=>`${r.segments>1?`<span class="tag seg" title="Объединено из отрезков">${r.segments} отрезка</span>`:''}${r.known_runtime&&!r.complete?'<span class="tag incomplete" title="Просмотр не завершён">недосмотрено</span>':''}`;
const segLine=s=>(s._segments&&s._segments.length>1)?`<div class="seg-list">${s._segments.map(x=>`<span>${clock(x.started_at)} · ${dur(x.played_seconds)} · ${esc(x.source)}</span>`).join('')}</div>`:'';

/* Настройки блоков главной: выбор хранится в браузере. */
const BLOCKS=[
  ['activity','Активность'],['quality','Качество'],['weekdays','Самые популярные дни'],['calendar','Календарь активности'],['libraries','Библиотеки'],['clients','Клиенты и устройства'],['genres','Жанры'],['actors','Актёры'],
  ['live','Сейчас играет'],['top','Смотрят больше всего'],['wrapped','Годовой отчёт'],['people','Люди'],
  ['history','История'],['stat_people','Карточка «Пользователи»'],['stat_transcode','Карточка «Транскод»']];
const DEFAULT_HIDDEN=[];
let _hidden=new Set(DEFAULT_HIDDEN);
try{const saved=JSON.parse(localStorage.getItem('jw_hidden_v2')||'null');if(Array.isArray(saved))_hidden=new Set(saved)}catch(e){}
function saveBlocks(){try{localStorage.setItem('jw_hidden_v2',JSON.stringify([..._hidden]))}catch(e){}}
function applyBlocks(){
  document.querySelectorAll('[data-block]').forEach(el=>el.classList.toggle('hidden',_hidden.has(el.dataset.block)));
  const g=document.querySelector('.grid2');
  if(g){const a=_hidden.has('activity'),q=_hidden.has('quality');
    g.classList.toggle('single',a!==q);
    g.classList.toggle('hidden',a&&q);}
}
function renderSettings(){
  const html=BLOCKS.map(([id,label])=>
    `<label class="toggle"><input type="checkbox" ${_hidden.has(id)?'':'checked'} onchange="toggleBlock('${id}',this.checked)">${esc(label)}</label>`).join('');
  ['blockToggles','modalBlockToggles'].forEach(id=>{const el=$(id);if(el)el.innerHTML=html});
}
function toggleBlock(id,on){on?_hidden.delete(id):_hidden.add(id);saveBlocks();applyBlocks()}
function resetBlocks(){_hidden=new Set(DEFAULT_HIDDEN);saveBlocks();applyBlocks();renderSettings()}
function toggleSettings(e){
  e.stopPropagation();
  $('settings').classList.toggle('hidden');
}
function openMore(){$('moreOverlay').classList.remove('hidden')}
function closeMore(){$('moreOverlay').classList.add('hidden')}
function openSettingsFromMore(){closeMore();openSettings()}
function changePeriod(){
  window._expanded=false;
  loadAll({resetHistory:true});
}
function manualRefresh(){
  const b=$('refreshBtn');
  if(b){b.classList.add('spin');setTimeout(()=>b.classList.remove('spin'),650)}
  loadAll();
}
function openSettings(){
  $('settings').classList.add('hidden');
  $('settingsOverlay').classList.remove('hidden');
  loadRules();
  loadBackupSettings();
  renderLanguageSettings();
  renderAccount();
}
function closeSettings(){$('settingsOverlay').classList.add('hidden')}
function renderAccount(){
  const sec=$('accountSection');if(!sec)return;
  const a=(JW.auth||{});
  const show=!!(a.enabled&&a.session&&a.authenticated);
  sec.classList.toggle('hidden',!show);
  if(!show)return;
  const u=$('accountUser');if(u)u.textContent=a.user||'';
  const st=$('passwordStatus');if(st){st.textContent='';}
}
async function changeDashboardPassword(){
  const st=$('passwordStatus');
  const cur=$('currentPassword').value;
  const p1=$('newPassword').value;
  const p2=$('newPassword2').value;
  if(!cur){st.textContent='Введите текущий пароль';return;}
  if(p1.length<6){st.textContent='Пароль должен быть не короче 6 символов';return;}
  if(p1!==p2){st.textContent='Пароли не совпадают';return;}
  st.textContent='…';
  try{
    await postJson('/api/auth/password',{current_password:cur,new_password:p1});
    st.textContent='Пароль изменён. Войдите заново…';
    setTimeout(()=>{location.href='/login'},700);
  }catch(e){st.textContent=e.message;}
}
async function logoutDashboard(){
  const st=$('passwordStatus');if(st)st.textContent='Выходим…';
  try{await postJson('/api/logout',{});}catch(e){}
  location.href='/login';
}
function renderLanguageSettings(){
  const sel=$('langSelect');if(sel)sel.value=JW.selected||'auto';
  const st=$('langStatus');if(st)st.textContent=JW.status||'';
}
function setLanguage(value){
  if(!['auto','ru','en'].includes(value))return;
  try{localStorage.setItem('jw_lang_v1',value)}catch(e){}
  document.cookie='jw_lang='+value+'; Path=/; Max-Age=31536000; SameSite=Lax';
  location.reload();
}
async function postJson(path,body){
  const r=await fetch(path,{method:'POST',headers:body?{'Content-Type':'application/json'}:{},
    body:body?JSON.stringify(body):undefined});
  if(!r.ok){
    if(await handleAuthError(r))throw new Error('auth_required');
    let msg=path+': '+r.status;
    try{const d=await r.json();if(d&&d.error)msg=localizeError(d.error_code,d.error);}catch(e){}
    throw new Error(msg);
  }
  return r.json();
}
const fmtBytes=n=>{n=Number(n)||0;
  if(n<1024)return `${Math.round(n)} Б`;
  if(n<1048576)return `${Math.round(n/1024)} КБ`;
  if(n<1073741824)return `${(n/1048576).toFixed(1)} МБ`;
  if(n<1099511627776)return `${(n/1073741824).toFixed(1)} ГБ`;
  return `${(n/1099511627776).toFixed(2)} ТБ`};
function ruleChecks(id,rows,label){
  const el=$(id);if(!el)return;
  el.innerHTML=rows.length?rows.map(row=>{
    const value=String(row.id??row);
    const name=esc(row.name??row);
    return `<label><input type="checkbox" value="${esc(value)}">${name}</label>`;
  }).join(''):'<span class="sub">Нет вариантов</span>';
}
function checkedRules(id){
  return [...$(id).querySelectorAll('input:checked')].map(x=>x.value);
}
let _excludedItems=[];
function renderExcludedItems(){
  const el=$('ruleItems');if(!el)return;
  if(!_excludedItems.length){el.innerHTML='<span class="sub">Пока ничего не исключено</span>';return}
  el.innerHTML=_excludedItems.map(it=>{
    const kind=it.type==='Series'?'Сериал':it.type==='Episode'?'Эпизод':it.type==='Movie'?'Фильм':'';
    return `<div class="rule-item-row">
    <span>${esc(it.name||it.id)}${kind?` <span class="sub">· ${kind}</span>`:''}${it.missing?' <span class="sub">· нет в медиатеке</span>':''}</span>
    <button class="linkbtn" onclick="removeExcludedItem('${esc(it.id)}')">Вернуть</button></div>`}).join('');
}
async function removeExcludedItem(id){
  _excludedItems=_excludedItems.filter(x=>x.id!==id);
  try{
    await postJson('/api/settings/rules',{excluded_items:_excludedItems.map(x=>x.id)});
    renderExcludedItems();
    if(document.body.classList.contains('library-page-on'))loadLibrary();else loadAll();
  }catch(e){$('ruleStatus').textContent='Не сохранилось: '+e.message;loadRules();}
}
async function loadRules(){
  if(!$('ruleComplete'))return;
  try{
    const [r,f,ex]=await Promise.all([
      api('/api/settings/rules'),api('/api/history/filters'),api('/api/settings/excluded-items')]);
    $('ruleComplete').value=String(r.complete_percent);
    $('ruleGap').value=String(Math.round(r.merge_gap_seconds/60));
    $('ruleMin').value=String(r.min_play_seconds);
    if($('ruleSyncInterval'))$('ruleSyncInterval').value=String(r.sync_interval_minutes??15);
    if($('ruleImageDays'))$('ruleImageDays').value=String(r.image_cache_days??7);
    ruleChecks('ruleLibraries',f.libraries||[]);
    ruleChecks('ruleUsers',f.users||[]);
    for(const id of ['ruleLibraries','ruleUsers']){
      const excluded=id==='ruleLibraries'?r.excluded_libraries:r.excluded_users;
      $(id).querySelectorAll('input').forEach(cb=>{cb.checked=excluded.includes(cb.value)});
    }
    _excludedItems=ex.items||[];
    renderExcludedItems();
    $('ruleStatus').textContent='';
  }catch(e){$('ruleStatus').textContent='Не удалось загрузить'}
}
async function saveRules(){
  const body={
    complete_percent:Number($('ruleComplete').value),
    merge_gap_minutes:Number($('ruleGap').value),
    min_play_seconds:Number($('ruleMin').value),
    sync_interval_minutes:Number($('ruleSyncInterval').value),
    image_cache_days:Number($('ruleImageDays').value),
    excluded_libraries:checkedRules('ruleLibraries'),
    excluded_users:checkedRules('ruleUsers'),
    excluded_items:_excludedItems.map(x=>x.id),
  };
  $('ruleStatus').textContent='Сохраняю…';
  try{
    const saved=await postJson('/api/settings/rules',body);
    if($('ruleSyncInterval'))$('ruleSyncInterval').value=String(saved.sync_interval_minutes??body.sync_interval_minutes);
    $('ruleStatus').textContent='Сохранено';loadAll();
  }
  catch(e){$('ruleStatus').textContent='Не сохранилось: '+e.message}
}
async function saveSyncInterval(){
  const status=$('syncStatus');
  const minutes=parseInt($('ruleSyncInterval').value,10);
  status.textContent='Сохраняю…';
  try{
    const r=await postJson('/api/settings/rules',{sync_interval_minutes:minutes});
    $('ruleSyncInterval').value=String(r.sync_interval_minutes);
    status.textContent=`Сохранено: каждые ${r.sync_interval_minutes} мин`;
  }catch(e){status.textContent='Не сохранилось: '+e.message}
}
async function saveImageCacheDays(){
  const status=$('imageCacheStatus');
  const days=Number($('ruleImageDays').value);
  if(!Number.isInteger(days)||days<1||days>365){status.textContent='Укажите число дней от 1 до 365';return}
  status.textContent='Сохраняю…';
  try{
    const r=await postJson('/api/settings/rules',{image_cache_days:days});
    $('ruleImageDays').value=String(r.image_cache_days);
    status.textContent='Сохранено';
  }catch(e){status.textContent='Не сохранилось: '+e.message}
}
async function refreshImageCache(){
  if(!confirm('Очистить кэш изображений и загрузить постеры заново?'))return;
  const status=$('imageCacheStatus');
  status.textContent='Обновляю…';
  try{
    const r=await postJson('/api/images/refresh',{scope:'all'});
    _imgRev=String(r.revision??_imgRev);
    status.textContent='Кэш изображений обновлён';
    if(document.body.classList.contains('library-page-on'))loadLibrary();else loadAll();
  }catch(e){status.textContent='Не удалось: '+e.message}
}
async function loadBackupSettings(){
  if(!$('backupInterval'))return;
  try{
    const d=await api('/api/backup');
    $('backupInterval').value=String(d.interval_days);
    $('backupInfo').textContent=d.last_backup
      ?`Последняя: ${clock(d.last_backup)}`
      :'Автоматических копий ещё нет';
    $('backupDownload').classList.toggle('hidden',!d.backups.length);
    $('backupRows').innerHTML=d.backups.length
      ?d.backups.map(b=>`<tr><td class="mono">${esc(b.file)}</td><td>${clock(b.at)}</td>
        <td>${fmtBytes(b.bytes)}</td>
        <td><button class="trash" title="Удалить копию" onclick="deleteBackup('${esc(b.file)}')">🗑</button></td></tr>`).join('')
      :'<tr><td colspan="4" class="sub">Копий пока нет</td></tr>';
  }catch(e){$('backupInfo').textContent='Не удалось загрузить настройки копий'}
}
async function deleteBackup(file){
  if(!confirm(`Удалить резервную копию ${file}?`))return;
  try{await postJson('/api/backup/delete',{file})}
  catch(e){alert('Не удалось удалить: '+e.message)}
  loadBackupSettings();
}
async function saveBackupInterval(){
  try{await postJson('/api/backup',{interval_days:Number($('backupInterval').value)})}
  catch(e){alert('Не сохранилось: '+e.message)}
  loadBackupSettings();
}
async function runBackupNow(){
  $('backupInfo').textContent='Создаю копию…';
  try{await postJson('/api/backup/run')}
  catch(e){alert('Копия не создана: '+e.message)}
  loadBackupSettings();
}
document.addEventListener('click',e=>{if(!e.target.closest('.settings-wrap'))$('settings').classList.add('hidden')});

function fmtUptime(sec){
  if(sec==null)return '—';
  let s=Math.max(0,Math.floor(Number(sec)||0));
  const d=Math.floor(s/86400);s%=86400;
  const h=Math.floor(s/3600);s%=3600;
  const m=Math.floor(s/60);
  if(d)return `${d} д ${h} ч`;
  if(h)return `${h} ч ${m} мин`;
  return `${m} мин`;
}
function renderServer(d){
  const host=d||{},mem=host.memory||{},jf=host.jellyfin||{},vols=host.volumes||[];
  const load=(host.load||[]).map(x=>Number(x).toFixed(2)).join(' · ');
  const jfNote=[jf.version,jf.name].filter(Boolean).join(' · ')||'—';
  const appVer=JW.app_version?'v'+JW.app_version:'';
  const cards=[
    ['Хост',fmtUptime(host.host_uptime_seconds),host.hostname||'—'],
    ['Jellyfin',fmtUptime(host.jellyfin_uptime_seconds),jfNote],
    ['JellyWatchers',fmtUptime(host.jellywatchers_uptime_seconds),
      [appVer,load?`load ${load}`:'сервис статистики'].filter(Boolean).join(' · ')],
    ['Память',mem.total?`${fmtBytes(mem.used)} / ${fmtBytes(mem.total)}`:'—',
      mem.total?`доступно ${fmtBytes(mem.available)}`:'нет данных'],
  ];
  $('serverCards').innerHTML=cards.map(([k,v,note])=>
    `<div class="stat"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div>
      <div class="note" title="${esc(note)}">${esc(note)}</div></div>`).join('');
  if(!vols.length){
    $('serverVolumes').innerHTML='<div class="empty">Нет данных</div>';
  }else{
    $('serverVolumes').innerHTML=vols.map(v=>{
      const pct=Number(v.used_pct)||0;
      const warn=pct>=90||(v.total>0&&v.free/v.total<0.1);
      const libs=(v.libraries||[]).join(' · ');
      const kind=String(v.storage_type||'')==='Network'?'сеть':(v.storage_type?'локальный':'');
      const sub=[kind,libs].filter(Boolean).join(' · ');
      return `<div class="server-vol">
        <div><div class="lib-name">${esc(v.mount||'—')}</div>
          <div class="server-sub">${esc(sub)}</div></div>
        <div class="lib-meta">${fmtBytes(v.free)} свободно · ${esc(pct)}%</div>
        <div class="bar" title="Занято ${esc(pct)}% из ${fmtBytes(v.total)}"><i class="${warn?'warn':''}" style="width:${Math.max(2,Math.min(100,pct))}%"></i></div>
      </div>`}).join('');
  }
  const jfStatus=jf.pending_restart?'Требуется перезапуск':(jf.update_available?'Доступно обновление':'Работает');
  const jfRows=[
    ['Версия',jf.version||'—'],
    ['Имя сервера',jf.name||'—'],
    ['Состояние',jfStatus],
    ['Операционная система',jf.operating_system||'—'],
    ['Сервис Jellyfin',fmtUptime(host.jellyfin_uptime_seconds)],
    ['Сервис JellyWatchers',fmtUptime(host.jellywatchers_uptime_seconds)],
  ];
  $('serverJellyfin').innerHTML=jfRows.map(([k,v])=>
    `<div class="server-kv"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join('');
  const libs=host.libraries||[];
  $('serverLibraries').innerHTML=libs.length?libs.map(l=>
    `<div class="server-lib"><div><div class="lib-name">${esc(l.name)}</div>
      <div class="path">${esc((l.paths||[]).join(' · '))}</div></div></div>`).join('')
    :'<div class="empty">Нет данных</div>';
  const errors=host.errors||[];
  $('serverErrors').classList.toggle('hidden',!errors.length);
  $('serverErrors').innerHTML=errors.map(e=>{
    let text=String(e||'');
    if(LANG==='en')text=text.replace(/^Хранилище:/,'Storage:');
    return `<div>${esc(text)}</div>`;
  }).join('');
  $('serverUpdated').textContent=host.collected_at?`обновлено ${clock(host.collected_at)}`:'';
}
let _libStatus='all';
let _libTimer=null;
let _libData=null;
function libSearchInput(){
  clearTimeout(_libTimer);
  _libTimer=setTimeout(loadLibrary,250);
}
function setLibStatus(status){
  _libStatus=status||'all';
  loadLibrary();
}
function fillLibSelect(id, values, allLabel){
  const el=$(id);
  if(!el)return;
  const current=el.value;
  el.innerHTML=`<option value="">${esc(allLabel)}</option>`+values.map(v=>{
    const value=typeof v==='object'?v.value:v;
    const label=typeof v==='object'?v.label:v;
    return `<option value="${esc(value)}">${esc(label)}</option>`;
  }).join('');
  if([...el.options].some(o=>o.value===current))el.value=current;
}
let _libraryTab='library';
let _keeperCategory='';
const KEEPER_CATEGORY_LABELS={
  ballast:LANG==='en'?'Ballast':'Балласт',
  one_watcher:LANG==='en'?'One watcher, long ago':'Один зритель, давно',
  duplicates:LANG==='en'?'4K duplicates':'4K-дубли'
};
function keeperCategoryLabel(id,fallback){
  return KEEPER_CATEGORY_LABELS[id]||fallback||id||'';
}
function keeperReason(r){
  const p=r.reason_params||{};
  if(r.reason_key==='ballast')return LANG==='en'?`No one watched · added ${p.age} days ago`:`Никто не смотрел · добавлен ${p.age} дн. назад`;
  if(r.reason_key==='one_watcher')return LANG==='en'?`Watched only by ${p.who} · ${p.idle} days ago`:`Смотрел только ${p.who} · ${p.idle} дн. назад`;
  if(r.reason_key==='duplicates')return LANG==='en'?`Have 4K version: ${p.names||''}`:`Есть 4K-версия: ${p.names||''}`;
  return r.reason||'';
}
const KEEPER_CATEGORY_HINTS={
  ballast:'Никто не смотрел дольше порога. Решение за вами: оставить тайтл или удалить файл вручную в Jellyfin. Хранитель ничего не удаляет.',
  one_watcher:'Смотрел только один человек и давно. Проверьте, нужен ли тайтл этому зрителю, прежде чем удалять.',
  duplicates:'Есть 4K-версия того же тайтла. Обычную версию можно удалить вручную, если качества 4K достаточно.'
};
let _keeperData=null;
let _keeperTimer=null;
function setLibraryTab(tab){
  _libraryTab=tab==='keeper'?'keeper':'library';
  $('libTabLibrary').classList.toggle('active',_libraryTab==='library');
  $('libTabKeeper').classList.toggle('active',_libraryTab==='keeper');
  $('libLibraryPane').classList.toggle('hidden',_libraryTab!=='library');
  $('libKeeperPane').classList.toggle('hidden',_libraryTab!=='keeper');
  if(_libraryTab==='keeper')loadKeeper();else loadLibrary();
}
function keeperSearchInput(){
  clearTimeout(_keeperTimer);
  _keeperTimer=setTimeout(loadKeeper,250);
}
function setKeeperCategory(cat){
  _keeperCategory=cat||'';
  loadKeeper();
}
function toggleKeeperSettings(){
  $('keeperSettings').classList.toggle('hidden');
}
async function loadKeeper(){
  const params=new URLSearchParams();
  const q=$('keeperSearch').value.trim();
  if(q)params.set('q',q);
  const library=$('keeperLibrary').value;
  if(library)params.set('library',library);
  const minSize=$('keeperMinSize').value;
  if(minSize&&minSize!=='0')params.set('min_size',minSize);
  const sort=$('keeperSort').value;
  if(sort)params.set('sort',sort);
  if(_keeperCategory)params.set('category',_keeperCategory);
  try{
    const data=await api('/api/keeper?'+params.toString());
    if(data.error)throw new Error(localizeError(data.error_code,data.error));
    _keeperData=data;
    fillLibSelect('keeperLibrary',(data.filters&&data.filters.libraries)||[],'Все библиотеки');
    renderKeeper(data);
  }catch(e){
    $('keeperList').innerHTML=`<div class="empty">Ошибка загрузки: ${esc(e.message)}</div>`;
    $('keeperEmpty').classList.add('hidden');
  }
}
function renderKeeper(data){
  const s=data.settings||{};
  const allCategories=data.categories||[];
  const totalAll=allCategories.reduce((a,c)=>a+(Number(c.count)||0),0);
  const cards=[
    ['Объём медиатеки',fmtBytes(data.total_size_bytes||0),'фильмы и сериалы в каталоге'],
    ['Можно освободить',fmtBytes(data.potential_savings_bytes||0),'без пробелов и проверок'],
    ['Кандидатов',String(data.filtered_count??0),'с учётом фильтров'],
  ];
  $('keeperCards').innerHTML=cards.map(([label,value,sub])=>
    `<div class="keeper-card"><div class="k-label">${esc(label)}</div>
      <div class="k-value">${esc(value)}</div><div class="k-sub">${esc(sub)}</div></div>`).join('');
  $('keeperCategories').innerHTML=
    `<button class="lib-chip ${!_keeperCategory?'active':''}" onclick="setKeeperCategory('')">Все <b>${totalAll}</b></button>`+
    allCategories.map(c=>`<button class="lib-chip ${_keeperCategory===c.id?'active':''}" onclick="setKeeperCategory('${esc(c.id)}')">
      ${esc(keeperCategoryLabel(c.id,c.label))} <b>${c.count}</b>${c.size_bytes?` · ${esc(fmtBytes(c.size_bytes))}`:''}</button>`).join('');
  $('keeperHint').textContent=`Хранитель ничего не удаляет — только показывает кандидатов. Балласт: без просмотров дольше ${s.ballast_days??180} дн. · один зритель: дольше ${s.one_watcher_days??180} дн. · 4K-дубли ${s.include_4k_duplicates?'включены':'выключены'}.`;
  const categoryHint=$('keeperCategoryHint');
  if(_keeperCategory&&KEEPER_CATEGORY_HINTS[_keeperCategory]){
    const foundCat=allCategories.find(c=>c.id===_keeperCategory)||{};
    const categoryLabel=keeperCategoryLabel(_keeperCategory,foundCat.label);
    categoryHint.innerHTML=`<b>${esc(categoryLabel)}:</b> ${esc(KEEPER_CATEGORY_HINTS[_keeperCategory])}`;
    categoryHint.classList.remove('hidden');
  }else categoryHint.classList.add('hidden');
  $('keeperBallastDays').value=s.ballast_days??180;
  $('keeperOneDays').value=s.one_watcher_days??180;
  $('keeperInclude4k').checked=!!s.include_4k_duplicates;
  $('libUpdated').textContent=data.updated_at?`обновлено ${clock(data.updated_at)}`:'ещё не синхронизировано';
  const list=data.candidates||[];
  $('keeperEmpty').classList.toggle('hidden',list.length>0);
  $('keeperList').innerHTML=list.map(r=>{
    const meta=[r.type==='Series'?'Сериал':'Фильм'];
    if(r.year)meta.push(String(r.year));
    if(r.library)meta.push(r.library);
    const extras=[];
    if(r.watchers){
      const names=(r.watcher_names||[]).join(', ');
      extras.push(`${r.watchers} ${plural(r.watchers,'зритель','зрителя','зрителей')}${names?': '+names:''}`);
    }else if(r.category==='duplicates') extras.push('Никто не смотрел');
    if(r.last_played)extras.push(`последний просмотр ${clock(r.last_played)}`);
    if(r.missing)extras.push('нет в медиатеке');
    const label=keeperCategoryLabel(r.category,(allCategories.find(c=>c.id===r.category)||{}).label);
    return `<div class="keeper-row">
      <div class="poster"><img src="${itemImg(r.id,200)}" ${missing} alt="" loading="lazy"></div>
      <div class="k-main">
        <div class="k-title"><span>${esc(r.name)}</span>
          <span class="keeper-tag ${esc(r.category)}">${esc(label)}</span>
          ${r.missing?'<span class="badge-miss">НЕТ В МЕДИАТЕКЕ</span>':''}</div>
        <div class="k-meta">${meta.map(esc).join(' · ')}</div>
        <div class="k-reason">${esc(keeperReason(r))}</div>
        ${extras.length?`<div class="k-extra">${esc(extras.join(' · '))}</div>`:''}
      </div>
      <div class="k-side">
        <div class="k-size">${esc(fmtBytes(r.size_bytes||0))}<small>размер</small></div>
        <button class="linkbtn k-action" onclick="showLibraryItem('${esc(r.id)}',{hideJellyfin:true})">Показать в медиатеке</button>
      </div>
    </div>`;
  }).join('');
}
async function saveKeeperSettings(){
  const status=$('keeperSettingsStatus');
  const ballast=parseInt($('keeperBallastDays').value,10);
  const one=parseInt($('keeperOneDays').value,10);
  const payload={
    ballast_days:Number.isFinite(ballast)?ballast:180,
    one_watcher_days:Number.isFinite(one)?one:180,
    include_4k_duplicates:$('keeperInclude4k').checked,
  };
  try{
    status.textContent='Сохраняю…';
    const r=await fetch('/api/keeper/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    if(await handleAuthError(r))return;
    const data=await r.json();
    if(!r.ok||data.error)throw new Error(localizeError(data.error_code,data.error||('HTTP '+r.status)));
    status.textContent='Сохранено';
    setTimeout(()=>{status.textContent='';},2000);
    loadKeeper();
  }catch(e){status.textContent='Ошибка: '+e.message;}
}
async function loadLibrary(){
  const params=new URLSearchParams();
  const q=$('libSearch').value.trim();
  if(q)params.set('q',q);
  const user=$('libUser').value;
  if(user)params.set('user_id',user);
  const type=$('libType').value;
  if(type)params.set('type',type);
  const library=$('libLibrary').value;
  if(library)params.set('library',library);
  const genre=$('libGenre').value;
  if(genre)params.set('genre',genre);
  const year=$('libYear').value;
  if(year)params.set('year',year);
  const sort=$('libSort').value;
  if(sort)params.set('sort',sort);
  params.set('status',_libStatus);
  try{
    const data=await api('/api/library?'+params.toString());
    if(data.error)throw new Error(localizeError(data.error_code,data.error));
    _libData=data;
    window._jellyfinUrl=data.jellyfin_url||window._jellyfinUrl||'';
    fillLibSelect('libUser',(data.users||[]).map(u=>({value:u.id,label:u.name})),'Все пользователи');
    fillLibSelect('libLibrary',(data.filters&&data.filters.libraries)||[],'Все библиотеки');
    fillLibSelect('libGenre',(data.filters&&data.filters.genres)||[],'Все жанры');
    fillLibSelect('libYear',(data.filters&&data.filters.years)||[],'Все годы');
    renderLibrary(data);
  }catch(e){
    $('libGrid').innerHTML=`<div class="empty">Ошибка загрузки: ${esc(e.message)}</div>`;
    $('libEmpty').classList.add('hidden');
  }
}
function renderLibrary(data){
  const userSelected=!!data.user_id;
  const s=data.summary||{};
  const chips=[
    ['all','Все',s.total||0,''],
    ['watched',userSelected?'Смотрел':'Смотрели',s.watched||0,''],
    ['unwatched',userSelected?'Не смотрел':'Никто не смотрел',s.unwatched||0,''],
    ['one_watcher','Смотрел только один',s.one_watcher||0,''],
    ['stale','Давно не смотрели',s.stale||0,`Без просмотров больше ${data.stale_days||90} дней`],
    ['recent','Недавно добавленные',s.recent||0,`Добавлены за последние ${data.recent_days||30} дней`],
    ['deleted','Удалённые',s.deleted||0,'Есть в истории, но удалены из Jellyfin'],
  ];
  $('libSummary').innerHTML=chips.map(([id,label,count,title])=>
    `<button class="lib-chip ${id===_libStatus?'active':''}" onclick="setLibStatus('${id}')"${title?` title="${esc(title)}"`:''}>
      ${esc(label)} <b>${esc(count)}</b></button>`).join('');
  $('libHint').textContent=`Давно не смотрели — больше ${data.stale_days||90} дн. без просмотра · недавно добавленные — за ${data.recent_days||30} дн.`;
  $('libUpdated').textContent=data.updated_at?`обновлено ${clock(data.updated_at)}`:'ещё не синхронизировано';
  const items=data.items||[];
  $('libEmpty').classList.toggle('hidden',items.length>0);
  $('libGrid').innerHTML=items.map(r=>{
    const meta=[r.type==='Series'?'Сериал':'Фильм'];
    if(r.year)meta.push(String(r.year));
    if(r.library)meta.push(r.library);
    const watchers=r.watchers?`${r.watchers} ${plural(r.watchers,'зритель','зрителя','зрителей')}`:'Никто не смотрел';
    const progress=r.type==='Series'&&r.total_episodes?`${r.episodes_watched||0}/${r.total_episodes}`:'';
    return `<div class="lib-card ${r.missing?'deleted':''} ${r.excluded?'excluded':''}" onclick="showLibraryItem('${esc(r.id)}')">
      <div class="poster">
        <img src="${itemImg(r.id,300)}" ${missing} alt="">
        ${r.missing?'<span class="badge-miss">НЕТ В МЕДИАТЕКЕ</span>':''}
        ${r.excluded?'<span class="lib-badge-excl" title="Просмотры не учитываются в статистике">ИСКЛЮЧЁН</span>':''}
        <span class="lib-watch ${r.watchers?'watched':'unwatched'}">${esc(watchers)}</span>
        ${progress?`<span class="lib-progress">${esc(progress)}</span>`:''}
      </div>
      <div class="lib-name">${esc(r.name)}</div>
      <div class="lib-meta">${meta.map(esc).join(' · ')}</div>
    </div>`;
  }).join('');
}
async function showLibraryItem(id,opts){
  try{
    const d=await api('/api/library/item?item_id='+encodeURIComponent(id));
    if(d.error)throw new Error(localizeError(d.error_code,d.error));
    const it=d.item;
    const isSeries=it.type==='Series';
    const modal=document.querySelector('.modal');
    modal.classList.add('backdrop');
    modal.classList.remove('user');
    $('mhero').style.background=`url('${itemImg(it.id,1200,'Backdrop')}') center/cover`;
    $('mtitle').innerHTML=esc(it.name)+missBadge(it);
    const stats=[];
    if(it.production_year)stats.push(`<div><b>${esc(it.production_year)}</b>год</div>`);
    if(it.library)stats.push(`<div><b>${esc(it.library)}</b>библиотека</div>`);
    if(it.run_ticks)stats.push(`<div><b>${esc(dur(it.run_ticks/10000000))}</b>длительность</div>`);
    if(Number(it.size_bytes)>0)stats.push(`<div><b>${fmtBytes(it.size_bytes)}</b>размер</div>`);
    stats.push(`<div><b>${d.watchers.length}</b>${plural(d.watchers.length,'зритель','зрителя','зрителей')}</div>`);
    if(isSeries)stats.push(`<div><b>${d.total_episodes||0}</b>серий</div>`);
    $('mstats').innerHTML=stats.join('');
    let html='';
    const bits=[];
    if(it.production_year)bits.push(esc(it.production_year));
    if(it.library)bits.push(esc(it.library));
    if(it.imdb_id)bits.push(`<a href="https://www.imdb.com/title/${esc(it.imdb_id)}/" target="_blank" rel="noopener">IMDb</a>`);
    if(it.tmdb_id)bits.push(`<a href="https://www.themoviedb.org/${isSeries?'tv':'movie'}/${esc(it.tmdb_id)}" target="_blank" rel="noopener">TMDb ${esc(it.tmdb_id)}</a>`);
    if(it.tvdb_id)bits.push(`TVDB ${esc(it.tvdb_id)}`);
    if(it.genres&&it.genres.length)bits.push(esc(it.genres.join(', ')));
    if(bits.length)html+=`<div class="meta-line">${bits.join(' · ')}</div>`;
    const jf=d.jellyfin_url||window._jellyfinUrl||'';
    if(jf&&!(opts&&opts.hideJellyfin))html+=`<div class="meta-line"><a href="${esc(jf)}/web/index.html#/details?id=${encodeURIComponent(it.id)}" target="_blank" rel="noopener">Открыть в Jellyfin ↗</a></div>`;
    if(it.missing)html+='<div class="empty" style="margin-top:12px">Элемент удалён из медиатеки Jellyfin — остались только метаданные и история.</div>';
    html+=`<div class="meta-line"><button class="linkbtn" onclick="toggleLibraryExcluded('${esc(it.id)}',${it.excluded?'true':'false'})">${it.excluded?'Учитывать в статистике':'Не учитывать в статистике'}</button>${it.excluded?' <span class="tag miss">Исключён из статистики</span>':''}${!it.missing?` <button class="linkbtn" onclick="refreshLibraryImage('${esc(it.id)}')">Обновить постер</button>`:''}</div>`;
    if(it.overview)html+=`<p class="overview">${esc(it.overview)}</p>`;
    html+='<div class="lib-section"><h3>Кто смотрел</h3>';
    if(!d.watchers.length)html+='<div class="empty">Никто ещё не смотрел</div>';
    else{
      html+='<div class="lib-watchers">'+d.watchers.map(w=>{
        const parts=[];
        if(isSeries){
          if(w.total_episodes)parts.push(`${w.watched_episodes||0} из ${w.total_episodes||0} серий`);
          else parts.push('серий пока нет');
          if(w.started_episodes>w.watched_episodes)parts.push('есть начатые');
        }else{
          parts.push(w.played?'просмотрено':'начато');
          if(w.play_count>1)parts.push(`${w.play_count} раз`);
        }
        if(w.last_played_at)parts.push(clock(w.last_played_at));
        return `<div class="lib-watcher"><b>${esc(w.user_name)}</b><span class="sub">${esc(parts.join(' · '))}</span></div>`;
      }).join('')+'</div>';
    }
    html+='</div>';
    if(isSeries){
      html+='<div class="lib-section"><h3>Сезоны и серии</h3>';
      if(!d.episodes.length)html+='<div class="empty">Серий нет</div>';
      else{
        const seasons={};
        d.episodes.forEach(ep=>{const sn=ep.season_number||0;(seasons[sn]=seasons[sn]||[]).push(ep)});
        html+=Object.keys(seasons).sort((a,b)=>Number(a)-Number(b)).map(sn=>{
          const eps=seasons[sn];
          return `<div class="lib-season"><div class="lib-season-head">${Number(sn)>0?`Сезон ${esc(sn)}`:'Без сезона'}</div>`+
            eps.map(ep=>{
              const who=(ep.watched_by||[]).map(u=>u.user_name).join(', ');
              const num=ep.episode_number?`${esc(ep.episode_number)}.`:'—';
              return `<div class="lib-episode"><span class="num">${num}</span><span>${esc(ep.name)}${ep.missing?' <span class="tag miss">удалена</span>':''}</span><span class="who ${who?'seen':''}">${esc(who||'не смотрели')}</span></div>`;
            }).join('')+'</div>';
        }).join('');
      }
      html+='</div>';
    }
    if(d.cast&&d.cast.length){
      html+='<div class="lib-section"><h3>В ролях</h3><div class="lib-people">'+d.cast.map(p=>
        `<div class="lib-person"><img src="${personImg(p.id,96)}" ${missing} alt=""><div><div>${esc(p.name)}</div>${p.role?`<div class="role">${esc(p.role)}</div>`:''}</div></div>`).join('')+'</div></div>';
    }
    html+='<div class="lib-section"><h3>Сессии</h3><div class="hist">'+
      ((d.sessions||[]).map(s=>sessionRow(s,true)).join('')||'<div class="empty">Сессий нет</div>')+'</div></div>';
    $('mcontent').innerHTML=html;
    $('overlay').classList.remove('hidden');
  }catch(e){alert('Ошибка деталей: '+e.message)}
}
async function toggleLibraryExcluded(id, excluded){
  try{
    const r=await api('/api/settings/rules');
    const ids=new Set(r.excluded_items||[]);
    if(excluded)ids.delete(id);else ids.add(id);
    await postJson('/api/settings/rules',{excluded_items:[...ids]});
    await showLibraryItem(id);
    if(document.body.classList.contains('library-page-on'))loadLibrary();else loadAll();
  }catch(e){alert('Не сохранилось: '+e.message)}
}
async function refreshLibraryImage(id){
  try{
    const r=await postJson('/api/images/refresh',{scope:'item',item_id:id});
    _imgRev=String(r.revision??_imgRev);
    await showLibraryItem(id);
    if(document.body.classList.contains('library-page-on'))loadLibrary();else loadAll();
  }catch(e){alert('Не удалось обновить постер: '+e.message)}
}

async function loadServer(){
  try{renderServer(await api('/api/server'))}
  catch(e){
    $('serverErrors').classList.remove('hidden');
    $('serverErrors').textContent='Ошибка загрузки: '+e.message;
  }
}

const DASH_LIVE_MS=10000;
const DASH_ACTIVE_FULL_MS=30000;
const DASH_IDLE_FULL_MS=180000;
const DASH_ERROR_FULL_MS=60000;
let _dashPlaying=false;
let _dashLastFull=0;
let _dashTickBusy=false;
let _dashFullBusy=false;
let _dashFullFailed=false;
let _dashLiveFailed=false;
let _dashLoadSeq=0;
function liveIsPlaying(rows){
  return (rows||[]).some(r=>!(r.paused===true||Number(r.paused)===1));
}
async function loadAll(options){
  options=options||{};
  const seq=++_dashLoadSeq;
  const days=$('period').value;
  _dashLastFull=Date.now();
  _dashFullBusy=true;
  try{
    const st=await api('/api/status');
    const [sum,daily,weekdays,calendar,libraries,clients,genres,actors,months,live,movies,series,users]=await Promise.all([
      api(withUser(`/api/stats/summary${days?`?days=${days}`:''}`)),
      api(withUser(`/api/stats/daily${days?`?days=${days}`:''}`)),
      api(withUser(`/api/stats/weekdays${days?`?days=${days}`:''}`)),
      api(withUser(`/api/stats/calendar?month=${encodeURIComponent(_calendarMonth)}`)),
      api(withUser(`/api/stats/libraries${days?`?days=${days}`:''}`)),
      api(withUser(`/api/stats/clients${days?`?days=${days}`:''}`)),
      api(withUser(`/api/stats/genres${days?`?days=${days}`:''}`)),
      api(withUser(`/api/stats/actors?limit=20${days?`&days=${days}`:''}`)),
      api(withUser('/api/stats/monthly')),
      api(withUser('/api/live')),
      api(withUser(`/api/stats/items?kind=movie&limit=12${days?`&days=${days}`:''}`)),
      api(withUser(`/api/stats/items?kind=series&limit=12${days?`&days=${days}`:''}`)),
      api(withUser(`/api/stats/users${days?`?days=${days}`:''}`))]);
    if(seq!==_dashLoadSeq)return;
    const statusText=`Jellyfin ${st.jellyfin_url} · опрос ${st.poll_interval}с`
      +(st.last_error?' · ОШИБКА: '+st.last_error:'');
    $('status').textContent=statusText;
    $('status').classList.toggle('err',/ошибк/i.test(statusText));
    $('sideInfo').textContent=st.jellyfin_url;
    $('serviceSince').textContent=st.service_started_at
      ?`Статистика с ${fmtDate(String(st.service_started_at).slice(0,10))}`:'';
    window._genres=genres;
    renderStats(sum);renderChart(daily);renderWeek(weekdays);renderCalendar(calendar);renderLibraries(libraries);
    renderClients(clients);renderGenres(genres);renderActors(actors);renderMonths(months);renderDonut(sum);renderLive(live);
    renderTop(movies,series);renderUsers(users);
    _dashPlaying=liveIsPlaying(live);
    _dashFullFailed=false;
    applyBlocks();
    loadDupBanner();
    await loadHistory({reset:!!options.resetHistory});
  }catch(e){
    if(seq!==_dashLoadSeq)return;
    _dashFullFailed=true;
    $('status').textContent='Ошибка загрузки: '+e.message;
    $('status').classList.add('err');
  }finally{
    if(seq===_dashLoadSeq)_dashFullBusy=false;
  }
}
async function refreshLiveOnly(){
  try{
    const live=await api(withUser('/api/live'));
    renderLive(live);
    const playing=liveIsPlaying(live);
    const wasFailed=_dashLiveFailed;
    _dashLiveFailed=false;
    if(playing!==_dashPlaying){
      _dashPlaying=playing;
      await loadAll();
      return;
    }
    const now=Date.now();
    const interval=wasFailed||_dashFullFailed?DASH_ERROR_FULL_MS
      :_dashPlaying?DASH_ACTIVE_FULL_MS:DASH_IDLE_FULL_MS;
    if(now-_dashLastFull>=interval)await loadAll();
  }catch(e){
    _dashLiveFailed=true;
    if(Date.now()-_dashLastFull>=DASH_ERROR_FULL_MS)await loadAll();
  }
}
async function dashboardTick(){
  if(document.hidden||_dashTickBusy||_dashFullBusy)return;
  _dashTickBusy=true;
  try{await refreshLiveOnly()}
  finally{_dashTickBusy=false}
}

function renderStats(s){
  const timeNote=Number(s.plays)?`учтено ${Number(s.timed_plays)||0} из ${s.plays}`:'';
  const cards=[['Просмотров','stat_plays',s.plays,'',''],
    ['Время','stat_time',humanHours(s.watch_hours),'',timeNote],
    ['Пользователи','stat_people',s.users,'из '+s.users_total,''],
    ['Транскод','stat_transcode',s.transcode_pct,'%','']];
  $('stats').innerHTML=cards.map(([k,block,v,u,note])=>
    `<div class="stat" data-block="${block}"${note?' title="Суммарное время по просмотрам с известной длительностью"':''}>
      <div class="k">${esc(k)}</div>
      <div class="v">${esc(v)} <small>${esc(u)}</small></div>
      ${note?`<div class="note">${esc(note)}</div>`:''}
    </div>`).join('');
  applyBlocks();
}
function renderChart(rows){
  if(!rows.length){$('chart').innerHTML='<div class="empty" style="width:100%">Нет данных</div>';return}
  const bucket=(rows[0]||{}).bucket||'day';
  const label=r=>bucket==='week'?`с ${day(r.day)}`:day(r.day);
  const prefix=bucket==='week'?'Неделя с ':bucket==='month'?'Месяц ':'';
  const max=Math.max(...rows.map(r=>Number(r.hours)||0),.1);
  $('chart').innerHTML=rows.map(r=>{
    const h=Math.max(3,(Number(r.hours)||0)/max*100);
    return `<div class="col" title="${esc(prefix)}${esc(day(r.day))}: ${humanHours(r.hours)} / ${esc(r.plays)} просмотров">
      <span class="val">${shortHours(r.hours)}</span>
      <div class="barwrap"><div class="bar" style="height:${h}%"></div></div>
      <span class="lbl">${esc(label(r))}</span></div>`}).join('');
}
function renderWeek(rows){
  if(!rows||!rows.length){$('weekChart').innerHTML='<div class="empty" style="width:100%">Нет данных</div>';return}
  const max=Math.max(...rows.map(r=>Number(r.plays)||0),1);
  const best=rows.reduce((a,b)=>(Number(b.plays)||0)>(Number(a.plays)||0)?b:a,rows[0]);
  $('weekChart').innerHTML=rows.map(r=>{
    const h=Math.max(3,(Number(r.plays)||0)/max*100);
    const top=r.weekday===best.weekday&&Number(r.plays)>0;
    return `<div class="col" title="${esc(weekdayLabel(r.weekday,r.label))}: ${esc(r.plays)} просмотров / ${humanHours(r.hours)}">
      <span class="val">${esc(r.plays)}</span>
      <div class="barwrap"><div class="bar" style="height:${h}%;${top?'background:linear-gradient(180deg,var(--accent2),var(--accent2-deep))':''}"></div></div>
      <span class="lbl">${esc(weekdayLabel(r.weekday,r.label))}</span></div>`}).join('');
  $('weekNote').textContent=Number(best.plays)
    ?`Лучший день: ${weekdayLabel(best.weekday,best.label)} · ${best.plays} просмотров`
    :'';
}
function renderMonths(rows){
  if(!rows||!rows.length){$('monthChart').innerHTML='<div class="empty" style="width:100%">Нет данных</div>';return}
  const max=Math.max(...rows.map(r=>Number(r.plays)||0),1);
  $('monthChart').innerHTML=rows.map(r=>{
    const n=Number(r.plays)||0,h=Math.max(3,n/max*100);
    const label=MON[Number(r.month.slice(5,7))-1]+' '+r.month.slice(2,4);
    return `<div class="col" title="${esc(r.month)}: ${esc(n)} просмотров">
      <span class="val">${esc(n)}</span>
      <div class="barwrap"><div class="bar" style="height:${h}%"></div></div>
      <span class="lbl">${esc(label)}</span></div>`}).join('');
}
function changeCalendarMonth(delta){
  const [y,m]=_calendarMonth.split('-').map(Number);
  _calendarMonth=monthKey(new Date(y,m-1+delta,1));
  loadCalendar();
}
async function loadCalendar(){
  try{
    const data=await api(withUser(`/api/stats/calendar?month=${encodeURIComponent(_calendarMonth)}`));
    renderCalendar(data);
  }catch(e){$('calendar').innerHTML=`<div class="empty">Ошибка календаря: ${esc(e.message)}</div>`}
}
function renderCalendar(data){
  if(Array.isArray(data)){
    return;
  }
  _calendarData=data||{month:_calendarMonth,days:[],summary:{}};
  const month=_calendarData.month||_calendarMonth;
  const days=_calendarData.days||[];
  const summary=_calendarData.summary||{};
  const [y,m]=month.split('-').map(Number);
  const first=new Date(y,m-1,1);
  const pad=(first.getDay()+6)%7;
  const today=new Date();
  const todayKey=`${today.getFullYear()}-${String(today.getMonth()+1).padStart(2,'0')}-${String(today.getDate()).padStart(2,'0')}`;
  let cells='<span class="cal-day empty"></span>'.repeat(pad);
  for(const day of days){
    const n=Number(day.plays)||0;
    const level=n===0?0:n===1?1:n<=3?2:n<=6?3:4;
    const users=(day.users||[]).slice(0,4);
    const dots=users.map(u=>`<span class="cal-dot" style="background:${userColor(u.id)}" title="${esc(u.name||'')}"></span>`).join('');
    const userNames=(day.users||[]).map(u=>u.name).filter(Boolean).join(', ');
    const title=`${fmtDate(day.date)}: ${n} ${plural(n,'просмотр','просмотра','просмотров')}`
      +(day.titles?` · ${day.titles} ${plural(day.titles,'тайтл','тайтла','тайтлов')}`:'')
      +(userNames?` · ${userNames}`:'');
    cells+=`<button type="button" class="cal-day${n?' has':''}${day.date===todayKey?' today':''}"
      data-date="${esc(day.date)}" data-level="${level}" title="${esc(title)}">
      <span class="cal-dnum">${Number(day.date.slice(8,10))}</span>
      <span class="cal-dcount">${n||''}</span>
      <span class="cal-dots">${dots}</span></button>`;
  }
  const trailing=(7-(pad+days.length)%7)%7;
  cells+='<span class="cal-day empty"></span>'.repeat(trailing);
  const total=Number(summary.total_plays)||0;
  const active=Number(summary.active_days)||0;
  const totalDays=Number(summary.total_days)||days.length||0;
  const current=Number(summary.current_streak)||0;
  const longest=Number(summary.longest_streak)||0;
  const best=summary.best_day;
  const bestLabel=best?`${best.date.slice(8,10)}.${best.date.slice(5,7)}`:'—';
  const bestSub=best?`${best.plays} ${plural(best.plays,'просмотр','просмотра','просмотров')}`:'';
  $('calendarSub').textContent=total
    ?`${total} ${plural(total,'просмотр','просмотра','просмотров')} · ${active} ${plural(active,'день','дня','дней')}`
    :'активность по дням';
  $('calendar').innerHTML=`<div class="cal-month-title">${esc(MONTHS_FULL[m-1]||month)} ${y}</div>
    <div class="cal-weekdays"><span>Пн</span><span>Вт</span><span>Ср</span><span>Чт</span><span>Пт</span><span>Сб</span><span>Вс</span></div>
    <div class="cal-month">${cells}</div>
    <div class="cal-summary">
      <div class="cal-stat"><div class="k">Активные дни</div><div class="v">${active} из ${totalDays}</div><div class="s">${totalDays?Math.round(active/totalDays*100):0}% месяца</div></div>
      <div class="cal-stat"><div class="k">Серия</div><div class="v">${current} ${plural(current,'день','дня','дней')}</div><div class="s">макс. ${longest}</div></div>
      <div class="cal-stat"><div class="k">Лучший день</div><div class="v">${esc(bestLabel)}</div><div class="s">${esc(bestSub)}</div></div>
      <div class="cal-stat"><div class="k">Просмотров</div><div class="v">${total}</div><div class="s">ср. ${esc(summary.average_per_active_day||0)} за активный день</div></div>
    </div>`;
  $('calToday').disabled=month===monthKey();
  const wrap=$('calendar');
  wrap.onclick=e=>{const cell=e.target.closest('.cal-day.has');if(cell&&cell.dataset.date)showCalendarDay(cell.dataset.date)};
}
function calendarDayRow(r,i){
  const title=sessionTitle(r);
  const time=r.started_at?clock(r.started_at).slice(-5):'';
  const played=Number(r.played_seconds)||0;
  const when=played?dur(played):'Jellyfin · без времени';
  const place=[r.device,r.client].filter(Boolean).join(' · ');
  const sub=[r.user_name,when,place].filter(Boolean).map(x=>`<span>${esc(x)}</span>`).join('');
  const missingNote=Number(r.missing)?'<span>нет в медиатеке</span>':'';
  return `<div class="day-row" data-i="${i}">
    <div class="day-poster"><img src="${itemImg(r.item_id,80)}" ${missing} alt=""></div>
    <div><div class="day-name">${esc(title)}</div><div class="day-sub">${sub}${missingNote}</div></div>
    <div class="day-side"><span>${esc(time)}</span><span class="pct">${esc(r.play_method||'')}</span></div>
  </div>`;
}
function openCalendarPlay(r){
  closeList();
  if(r.item_type==='Series'||(!r.item_id&&r.series_name))showSeries(r.series_name||'');
  else if(r.item_id)showDetail('item',r.item_id);
}
async function showCalendarDay(dateStr){
  try{
    const rows=await api(withUser(`/api/stats/calendar/day?date=${encodeURIComponent(dateStr)}`));
    window._calendarRows=rows;
    const d=new Date(dateStr+'T00:00:00');
    const year=d.getFullYear()!==new Date().getFullYear()?` ${d.getFullYear()}`:'';
    $('listTitle').textContent=`${d.getDate()} ${MONTHS_GEN[d.getMonth()]}${year}`;
    $('listBody').className='day-list';
    $('listBody').innerHTML=rows.length
      ?rows.map(calendarDayRow).join('')
      :'<div class="empty">В этот день просмотров не было</div>';
    $('listBody').onclick=e=>{
      const row=e.target.closest('.day-row');if(!row)return;
      const play=(window._calendarRows||[])[Number(row.dataset.i)];if(play)openCalendarPlay(play);
    };
    $('listOverlay').classList.remove('hidden');
  }catch(e){alert('Ошибка дня: '+e.message)}
}
$('calPrev').onclick=()=>changeCalendarMonth(-1);
$('calNext').onclick=()=>changeCalendarMonth(1);
$('calToday').onclick=()=>{_calendarMonth=monthKey();loadCalendar()};
function renderLibraries(rows){
  if(!rows||!rows.length){$('libList').innerHTML='<div class="empty">Нет данных</div>';return}
  const max=Math.max(...rows.map(r=>Number(r.hours)||0),.01);
  $('libList').innerHTML=rows.map(r=>{
    const w=Math.max(2,(Number(r.hours)||0)/max*100);
    return `<div class="lib-row">
      <div class="lib-name" title="${esc(r.library)}">${esc(r.library)}</div>
      <div class="lib-meta">${shortHours(r.hours)} · ${esc(r.plays)} · ${esc(r.users)} чел.</div>
      <div class="lib-bar" title="${esc(r.share)}% времени"><i style="width:${w}%"></i></div>
    </div>`}).join('');
}
let _genresExpanded=false;
function renderGenres(rows){
  if(!rows||!rows.length){
    $('genreList').innerHTML='<div class="empty">Нет данных</div>';
    $('genreMore').classList.add('hidden');return;
  }
  const max=Math.max(...rows.map(r=>Number(r.plays)||0),1);
  const top=8;
  const shown=_genresExpanded?rows:rows.slice(0,top);
  $('genreList').innerHTML=shown.map(r=>{
    const w=Math.max(2,(Number(r.plays)||0)/max*100);
    const tip=`${cap(r.genre)}: ${r.plays} · ${r.users} чел. · ${r.share}%`;
    return `<div class="genre-card" onclick="showGenreTitles('${esc(r.genre)}')" title="${esc(tip)}">
      <div class="genre-top"><span class="genre-name">${esc(cap(r.genre))}</span>
        <span class="genre-share">${esc(r.share)}%</span></div>
      <div class="genre-meta">${esc(r.plays)} · ${esc(r.users)} чел.</div>
      <div class="genre-bar"><i style="width:${w}%"></i></div>
    </div>`}).join('');
  const more=$('genreMore');
  more.classList.toggle('hidden',rows.length<=top);
  more.textContent=_genresExpanded?'Свернуть':`Ещё ${rows.length-top} →`;
  more.setAttribute('aria-expanded',_genresExpanded?'true':'false');
}
function toggleGenres(){_genresExpanded=!_genresExpanded;renderGenres(window._genres||[])}

const actorImg=(id,w=160)=>`/api/image/person/${encodeURIComponent(id)}?width=${w}&v=${encodeURIComponent(_imgRev)}`;
function actorCard(r,uid,global){
  const n=Number(r.titles ?? r.plays)||0,u=Number(r.users)||0;
  const label=`${n} ${plural(n,'тайтл','тайтла','тайтлов')}`;
  const badge=global&&u?`<span class="actor-badge">${u} чел.</span>`:'';
  const title=global?`${r.name}: ${label}, ${u} чел.`:'Тайтлы с этим актёром';
  return `<div class="actor-card" data-pid="${esc(r.person_id)}" data-name="${esc(r.name)}"
      data-uid="${esc(uid||'')}" onclick="showActorTitles(this.dataset.pid,this.dataset.name,this.dataset.uid)"
      title="${esc(title)}">
    <span class="actor-photo"><b>${esc((r.name||'?').charAt(0).toUpperCase())}</b>
      <img src="${actorImg(r.person_id)}" ${missing} alt="">${badge}</span>
    <div class="actor-name" title="${esc(r.name)}">${esc(cap(r.name))}</div>
    <div class="actor-meta">${esc(label)}</div>
  </div>`;
}
function renderActors(rows){
  const list=$('actorList');
  if(!rows||!rows.length){
    list.innerHTML='<div class="empty">Нет данных</div>';return;
  }
  list.innerHTML=rows.map(r=>actorCard(r,'',true)).join('');
  requestAnimationFrame(initStripHints);
}
function renderUserActors(rows){
  const list=$('userActors');if(!list)return;
  list.innerHTML=(rows||[]).length
    ?rows.map(r=>actorCard(r,window._userDetailId||'')).join('')
    :'<div class="empty">Нет данных</div>';
  requestAnimationFrame(initStripHints);
}
function decadeLabel(y){return LANG==='en'?`${y}s`:`${y}-е`}
function renderUserTastes(genres,decades){
  const render=(id,rows,label)=>{
    const el=$(id);if(!el)return;
    if(!rows||!rows.length){el.innerHTML='<div class="empty">Нет данных</div>';return}
    const list=rows.slice(0,6);
    const max=Math.max(...list.map(r=>Number(r.titles)||0),1);
    el.innerHTML=list.map(r=>{
      const name=label?label(r):cap(r.genre);
      const w=Math.max(2,(Number(r.titles)||0)/max*100);
      return `<div class="taste-row" title="${esc(name)}: ${esc(r.titles)} тайтлов · ${esc(r.share)}%">
        <span class="taste-name">${esc(name)}</span>
        <span class="taste-bar"><i style="width:${w}%"></i></span>
        <span class="taste-val">${esc(r.share)}%</span>
      </div>`;
    }).join('');
  };
  render('userGenres',genres,null);
  render('userDecades',decades,r=>decadeLabel(r.decade));
}
function updateStripHint(shell){
  const strip=shell.querySelector('.actor-strip,.title-strip');if(!strip)return;
  const max=strip.scrollWidth-strip.clientWidth;
  const left=strip.scrollLeft>4, right=max>4&&max-strip.scrollLeft>4;
  shell.classList.toggle('can-left',left);
  shell.classList.toggle('can-right',right);
  [['left',left],['right',right]].forEach(([dir,show])=>{
    const b=shell.querySelector('.strip-arrow.'+dir);
    if(!b)return;
    b.tabIndex=show?0:-1;
    b.setAttribute('aria-hidden',show?'false':'true');
  });
}
function initStripHints(){
  document.querySelectorAll('.strip-shell').forEach(shell=>{
    if(!shell._stripInit){
      const strip=shell.querySelector('.actor-strip,.title-strip');if(!strip)return;
      shell._stripInit=true;
      const arrow=(dir,label,char)=>{
        const b=document.createElement('button');
        b.type='button';b.className='strip-arrow '+dir;
        b.setAttribute('aria-label',label);b.title=label;b.textContent=char;
        b.onclick=()=>strip.scrollBy({
          left:(dir==='right'?1:-1)*Math.max(220,Math.round(strip.clientWidth*.75)),
          behavior:'smooth'
        });
        shell.append(b);
      };
      arrow('left','Листать влево','‹');
      arrow('right','Листать вправо','›');
      strip.addEventListener('scroll',()=>updateStripHint(shell),{passive:true});
      if(window.ResizeObserver)new ResizeObserver(()=>updateStripHint(shell)).observe(strip);
      else window.addEventListener('resize',()=>updateStripHint(shell));
    }
    updateStripHint(shell);
  });
}
window.addEventListener('resize',()=>requestAnimationFrame(initStripHints));

const personImg=(id,w=160)=>`/api/image/person/${encodeURIComponent(id)}?width=${w}&v=${encodeURIComponent(_imgRev)}`;
async function loadDupBanner(){
  const b=$('dupBanner');if(!b)return;
  try{
    const d=await api('/api/actors/duplicates');
    const n=(d.groups||[]).length;
    b.classList.toggle('hidden',!n);
    if(n)b.textContent=`⚠ Найдены дубли актёров: ${n} · открыть список`;
  }catch(e){b.classList.add('hidden')}
}
function markPrimary(radio){
  const cards=radio.closest('.dup-cards')?.querySelectorAll('.dup-card')||[];
  cards.forEach(c=>c.classList.toggle('primary',c.contains(radio)));
}
function dupGroupHtml(g,i){
  const members=g.people||[];
  const label=g.provider||'TMDb';
  const title=g.value?`${label}: ${g.value}`:'Совпадение по имени';
  const tone=['high','medium','low'].includes(g.confidence_tone)?g.confidence_tone:'medium';
  const confLabel=g.confidence_label||'Средняя';
  const rawScore=g.confidence==null?null:Number(g.confidence);
  const score=Number.isFinite(rawScore)?rawScore:null;
  const confText=score===null?confLabel:`${confLabel} · ${score}%`;
  const reasons=(g.reasons||[]).map(r=>`<span>${esc(r)}</span>`).join('');
  return `<div class="dup-group" data-key="${esc(g.id)}">
    <div class="dup-group-head"><h2>${esc(title)}</h2>
      <span class="dup-conf ${tone}" title="Уверенность совпадения: ${score===null?'—':score+'%'}">${esc(confText)}</span>
      ${(g.providers||[]).filter(p=>!(p.provider===g.provider&&p.value===g.value))
        .map(p=>`<span class="dup-count">${esc(p.provider)}: ${esc(p.value)}</span>`).join('')}
      <span class="dup-count">${members.length} записей</span></div>
    ${reasons?`<div class="dup-reasons">${reasons}</div>`:''}
    <div class="dup-cards">${members.map((p,j)=>{
      const titles=(Array.isArray(p.titles)?p.titles:[]).filter(t=>typeof t==='string'&&t.trim());
      const titlesHtml=!titles.length
        ?'<div class="duptitles duptitles-empty">Не найден в тайтлах медиатеки</div>'
        :titles.length<=3
          ?`<div class="duptitles"><b>Тайтлы:</b> ${titles.map(t=>esc(t)).join(', ')}</div>`
          :`<details class="duptitles"><summary><b>Тайтлы:</b> ${titles.slice(0,2).map(t=>esc(t)).join(', ')} <span class="duptitles-more">+${titles.length-2}</span></summary><div class="duptitles-list">${titles.map(t=>`<div>${esc(t)}</div>`).join('')}</div></details>`;
      return `<div class="dup-card" data-pid="${esc(p.id)}">
      <img src="${personImg(p.id)}" ${missing} alt="">
      <div class="nm">${esc(p.name)}</div>
      <div class="idline">${[
        p.imdb_id?`IMDb ${esc(p.imdb_id)}`:'',
        p.tmdb_id?`TMDb ${esc(p.tmdb_id)}`:'',
        p.tvdb_id?`TVDB ${esc(p.tvdb_id)}`:'',
      ].filter(Boolean).join(' · ')}</div>
      ${titlesHtml}
      <label><input type="radio" name="primary-${i}" ${j===0?'checked':''} onchange="markPrimary(this)"> оставить основным</label>
      <label><input type="checkbox" ${p.ignored?'checked':''}
        onchange="toggleIgnore('${esc(p.id)}',this.checked)"> не учитывать</label>
    </div>`}).join('')}</div>
    <div class="dup-actions"><button class="linkbtn" onclick="mergeGroup(this.closest('.dup-group'))">Объединить</button></div>
  </div>`;
}
let _dupGroupsAll=[],_dupsExpanded=false;
const DUP_PAGE=20;
function renderDupGroups(){
  if(!$('dupGroups'))return;
  const list=_dupsExpanded?_dupGroupsAll:_dupGroupsAll.slice(0,DUP_PAGE);
  $('dupGroups').innerHTML=list.map(dupGroupHtml).join('')
    ||'<div class="empty">Дубли не найдены</div>';
  $('dupGroups').querySelectorAll('input[type=radio]:checked').forEach(r=>markPrimary(r));
  const more=$('dupMore');
  const hidden=Math.max(0,_dupGroupsAll.length-DUP_PAGE);
  more.classList.toggle('hidden',!hidden);
  more.textContent=_dupsExpanded?'Свернуть':`Показать ещё ${hidden}`;
}
function toggleDups(){_dupsExpanded=!_dupsExpanded;renderDupGroups();
  $('dupGroups').scrollIntoView({block:'nearest'})}
async function loadDuplicates(){
  if($('dupGroups')){
    try{
      const d=await api('/api/actors/duplicates');
      $('dupInterval').value=String(d.interval_hours||24);
      $('dupScanInfo').textContent=d.scanned_at?`Проверено: ${clock(d.scanned_at)}`:'Ещё не проверялось';
      _dupGroupsAll=d.groups||[];_dupsExpanded=false;renderDupGroups();
      $('ignoredPeople').innerHTML=(d.ignored_people||[]).map(p=>
        `<span class="ignored-chip">${esc(p.name||p.id)}
          <button onclick="toggleIgnore('${esc(p.id)}',false)" title="Вернуть в учёт">×</button></span>`).join('')
        ||'<span class="ap-note">Список пуст</span>';
      loadActorAliases();
    }catch(e){$('dupGroups').innerHTML=`<div class="settings-note">Ошибка: ${esc(e.message)}</div>`}
  }
}
async function loadActorAliases(){
  if(!$('actorAliases'))return;
  try{
    const d=await api('/api/actors/people');
    $('actorAliases').innerHTML=(d.groups||[]).map(g=>`<div class="alias-group">
      <span><b>${esc(g.canonical_name)}</b> ← ${g.aliases.map(a=>esc(a.name)).join(', ')}</span>
      ${g.aliases.map(a=>`<button class="linkbtn" onclick="unmergeActor('${esc(a.id)}')" title="Разделить">× ${esc(a.name)}</button>`).join('')}
    </div>`).join('')||'<span class="ap-note">Список пуст</span>';
  }catch(e){$('actorAliases').innerHTML='<span class="ap-note">Ошибка загрузки</span>'}
}
async function mergeGroup(group){
  const primary=group.querySelector('input[type=radio]:checked')?.closest('.dup-card')?.dataset.pid||'';
  const aliases=[...group.querySelectorAll('.dup-card')].map(c=>c.dataset.pid).filter(id=>id&&id!==primary);
  if(!primary||!aliases.length){alert('Выберите основной и хотя бы один дубль');return}
  try{
    await postJson('/api/actors/merge',{canonical_id:primary,alias_ids:aliases});
    $('dupStatus').textContent='Объединено';
    loadDuplicates();loadDupBanner();
  }catch(e){alert('Не удалось объединить: '+e.message)}
}
async function unmergeActor(aliasId){
  try{
    await postJson('/api/actors/unmerge',{alias_id:aliasId});
    $('dupStatus').textContent='Разделено';
    loadDuplicates();loadDupBanner();
  }catch(e){alert('Не удалось разделить: '+e.message)}
}
async function toggleIgnore(personId,on){
  try{
    await postJson('/api/actors/ignore',{person_id:personId,ignored:on});
    $('dupStatus').textContent=on?'Исключено из учёта':'Возвращено в учёт';
    loadDuplicates();loadDupBanner();
  }catch(e){alert('Не удалось изменить: '+e.message)}
}
async function scanDuplicates(){
  $('dupStatus').textContent='Проверяем…';
  try{
    await postJson('/api/actors/scan',{});
    $('dupStatus').textContent='Проверка завершена';
    loadDuplicates();loadDupBanner();
  }catch(e){$('dupStatus').textContent='Ошибка: '+e.message}
}
async function setScanInterval(){
  try{
    await postJson('/api/actors/scan-interval',{hours:Number($('dupInterval').value)||24});
    $('dupStatus').textContent='Периодичность сохранена';
  }catch(e){$('dupStatus').textContent='Ошибка: '+e.message}
}
async function loadWrapped(){
  const sel=$('wrappedYear');
  try{
    const d=await api(withUser(`/api/stats/wrapped${sel.value?`?year=${encodeURIComponent(sel.value)}`:''}`));
    const years=d.years&&d.years.length?d.years:[d.year];
    sel.innerHTML=years.map(y=>`<option value="${y}" ${y===d.year?'selected':''}>${y}</option>`).join('');
    renderWrapped(d);
  }catch(e){$('wrappedBody').innerHTML=`<div class="empty">Ошибка: ${esc(e.message)}</div>`}
}
function renderWrapped(d){
  const list=(entries,key)=>entries&&entries.length
    ?entries.map((r,i)=>`<div class="wrow" title="${esc(r.plays)} просмотров"><span class="wname">${i+1}. ${esc(r[key]||'—')}</span><span>${esc(r.viewers)} зрит.</span></div>`).join('')
    :'<div class="wrow"><span>Нет данных</span></div>';
  const facts=[];
  if(d.best_day)facts.push(['Лучший день',`${fmtDate(d.best_day.date)} · ${d.best_day.plays}`]);
  if(d.top_user)facts.push(['Активнее всех',`${d.top_user.user_name||'—'} · ${d.top_user.plays}`]);
  if(d.top_weekday)facts.push(['Любимый день недели',`${weekdayLabel(d.top_weekday.weekday,d.top_weekday.label)} · ${d.top_weekday.plays}`]);
  if(d.top_genre)facts.push(['Любимый жанр',`${cap(d.top_genre.genre)} · ${d.top_genre.plays}`]);
  $('wrappedBody').innerHTML=`
    <div><div class="year">${esc(d.year)}</div>
      <div class="nums">
        <div><b>${esc(d.plays)}</b>просмотров</div>
        <div><b>${esc(d.titles)}</b>тайтлов</div>
        <div><b>${esc(d.viewers)}</b>зрителей</div>
      </div>
      <div class="wnote">Сериалы считаются один раз; эпизоды — как просмотры.</div>
    </div>
    <div class="cols">
      <div class="wcard"><h3>Топ фильмов</h3>${list(d.movies,'item_name')}</div>
      <div class="wcard"><h3>Топ сериалов</h3>${list(d.series,'item_name')}</div>
      <div class="wcard"><h3>Итоги</h3>${facts.length?facts.map(([k,v])=>`<div class="wrow"><span>${esc(k)}</span><span>${esc(v)}</span></div>`).join(''):'<div class="wrow"><span>Нет данных</span></div>'}</div>
    </div>`;
}
function renderDonut(s){
  const p=Number(s.transcode_pct)||0;
  $('donut').style.background=`conic-gradient(var(--good) 0 ${100-p}%,var(--accent) ${100-p}% 100%)`;
  $('donut').innerHTML=`<b>${Math.round(100-p)}%</b>`;
  $('legend').innerHTML=`<span><i style="background:var(--good)"></i>Прямой поток ${Math.round(100-p)}%</span>
    <span><i style="background:var(--accent)"></i>Транскодирование ${p}%</span>
    <span class="legend-note">${esc(s.transcodes??0)} из ${esc(s.plays??0)} просмотров с транскодированием</span>`;
}
function renderLive(rows){
  if(!rows.length){$('liveGrid').innerHTML='<div class="empty" style="grid-column:1/-1">Ничего не играет — потоки появятся здесь автоматически</div>';return}
  $('liveGrid').innerHTML=rows.map(r=>{
    const runSec=Number(r.run_ticks||0)/1e7;
    const posSec=Math.max(0,Number(r.position_ticks||0)/1e7);
    const pct=Math.max(0,Math.min(100,Number(r.progress_pct!=null?r.progress_pct:r.completion)||0));
    const hasProgress=runSec>0;
    const remaining=Math.max(0,runSec-Math.min(runSec,posSec));
    const pctText=pct>0&&pct<1?'<1%':`${Math.round(pct)}%`;
    const code=episodeCode(r);
    const title=r.item_type==='Episode'&&r.series_name
      ?`<div class="t">${esc(r.series_name)}</div>${code?`<div class="ep">${esc(code)}</div>`:''}<div class="t sub">${esc(r.item_name||'—')}</div>`
      :`<div class="t">${esc(r.item_name||'—')}</div>`;
    const paused=r.paused===true||Number(r.paused)===1;
    const bgType=r.item_type==='Episode'?'Primary':'Backdrop';
    const bg=itemImg(r.item_id,900,bgType);
    const state=paused?'⏸ Пауза':'▶ Играет';
    return `<article class="live-card${paused?' paused':''}" title="${state}">
      <div class="bg" style="background-image:url('${bg}')"></div>
      <div class="body" onclick="showDetail('user','${esc(r.user_id)}')">
        <div class="poster-wrap">
          ${missBadge(r)}<img class="poster" src="${itemImg(r.item_id,160)}" ${missing} alt="">
          <span class="live-state${paused?' paused':''}" title="${state}">${paused?'⏸':'▶'}</span>
        </div>
        <div>
          ${title}
          <div class="m"><span class="tag ${paused?'paused':'playing'}">${state}</span>
            <span>${esc(r.user_name||'')}</span><span>${esc(r.client||'')}</span>
            <span>${esc(r.device||'')}</span></div>
          <div class="m"><span class="tag ${r.play_method==='Transcode'?'tr':'direct'}">${esc(r.play_method||'—')}</span>
            <span>${dur(r.played_seconds)}</span></div>
          ${hasProgress?`<div class="live-progress" title="Просмотрено ${pctText} · осталось ${dur(remaining)}">
            <span>${playTime(posSec)} / ${playTime(runSec)}</span><b>${pctText}</b></div>`:''}
        </div>
      </div>${hasProgress?`<div class="progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(pct)}" title="Прогресс просмотра ${pctText}"><i style="width:${pct}%"></i></div>`:''}</article>`}).join('');
}
function renderClients(d){
  const list=(id,rows)=>{
    if(!rows||!rows.length){$(id).innerHTML='<div class="empty">Нет данных</div>';return}
    const max=Math.max(...rows.map(r=>Number(r.hours)||0),.01);
    $(id).innerHTML=rows.map(r=>{
      const w=Math.max(2,(Number(r.hours)||0)/max*100);
      const extra=r.transcode_pct?` · транскод ${r.transcode_pct}%`:'';
      return `<div class="client-row" title="${esc(r.name)}: ${humanHours(r.hours)} · ${esc(r.plays)} просмотров${extra}">
        <span class="n">${esc(r.name)}</span>
        <span class="bar"><i style="width:${w}%"></i></span>
        <span class="m">${shortHours(r.hours)} · ${esc(r.plays)}</span></div>`}).join('');
  };
  list('clientList', d.clients||[]);list('deviceList', d.devices||[]);
}
function showSeries(name){return showDetail('item','',`series_name=${encodeURIComponent(name)}`)}
function posterCard(r,isSeries,userView){
  const action=isSeries
    ?`closeList();showSeries('${esc(r.series_name||r.item_name)}')`
    :`closeList();showDetail('item','${esc(r.item_id)}')`;
  const sub=userView?'':`${esc(r.viewers)} зрит. · ${dateRu(r.last_played)}`;
  const roleText=(r.roles||[]).filter(Boolean).join(', ');
  const tip=userView?''
    :(isSeries?` title="${esc(r.episodes||0)} просмотренных эпизодов · ${shortHours(r.hours)}"`
              :` title="${shortHours(r.hours)}"`);
  return `<div class="pcard"${tip} onclick="${action}">
    ${missBadge(r)}<div class="ph">${esc((r.item_name||'?').charAt(0).toUpperCase())}</div>
    <img src="${itemImg(r.item_id,260)}" ${missing} alt="">
    <div class="shade"><div class="t">${esc(r.item_name||'')}</div>
      ${roleText?`<div class="s role" title="Роль: ${esc(roleText)}">Роль: ${esc(roleText)}</div>`:''}
      ${sub?`<div class="s">${sub}</div>`:''}</div></div>`;
}
function titleCard(r,isSeries){
  const action=isSeries
    ?`closeList();showSeries('${esc(r.series_name||r.item_name)}')`
    :`closeList();showDetail('item','${esc(r.item_id)}')`;
  const name=isSeries?(r.series_name||r.item_name||'?'):(r.item_name||'?');
  const n=Number(r.plays)||0;
  return `<div class="title-card" onclick="${action}" title="${esc(name)}">
    <span class="mini">${missBadge(r)}<b>${esc(name.charAt(0).toUpperCase())}</b>
      <img src="${itemImg(r.item_id,260)}" ${missing} alt=""></span>
    <div class="tc-name">${esc(name)}</div>
    <div class="tc-meta">${n}×</div></div>`;
}
function renderTop(movies,series){
  window._topMovies=movies||[];window._topSeries=series||[];
  renderTopLists();
}
function renderTopLists(){
  if(!$('topMovies'))return;
  const filtered=rows=>(rows||[]).filter(r=>_showDeleted||!Number(r.missing));
  const grid=(id,rows,isSeries)=>{
    const list=filtered(rows);
    if(!list.length){$(id).innerHTML='<div class="empty" style="grid-column:1/-1">Нет данных</div>';return}
    $(id).innerHTML=list.map(r=>posterCard(r,isSeries)).join('');
  };
  grid('topMovies',window._topMovies,false);
  grid('topSeries',window._topSeries,true);
}
async function showAll(kind){
  const days=$('period').value;
  try{
    const rows=await api(`/api/stats/items?kind=${kind}&limit=100${days?`&days=${days}`:''}`);
    window._listRows=rows;window._listKind=kind;
    $('listTitle').textContent=kind==='movie'?'Все фильмы':'Все сериалы';
    renderTitleList();
    $('listOverlay').classList.remove('hidden');
  }catch(e){alert('Ошибка списка: '+e.message)}
}
async function showActorTitles(pid,name,uid){
  const days=$('period').value;
  try{
    let url=`/api/stats/actor-items?person_id=${encodeURIComponent(pid)}&limit=100`;
    if(days)url+=`&days=${days}`;
    if(uid)url+=`&user_id=${encodeURIComponent(uid)}`;
    else url=withUser(url);
    const rows=await api(url);
    window._listRows=rows;window._listKind='';
    $('listTitle').textContent=`Тайтлы: ${name||'Актёр'}`;
    renderTitleList();
    $('listOverlay').classList.remove('hidden');
  }catch(e){alert('Ошибка списка: '+e.message)}
}
async function showGenreTitles(genre){
  const days=$('period').value;
  try{
    let url=`/api/stats/items?genre=${encodeURIComponent(genre)}&limit=100`;
    if(days)url+=`&days=${days}`;
    url=withUser(url);
    const rows=await api(url);
    window._listRows=rows;window._listKind='';
    $('listTitle').textContent=`Жанр: ${genre}`;
    renderTitleList();
    $('listOverlay').classList.remove('hidden');
  }catch(e){alert('Ошибка списка: '+e.message)}
}
function closeList(){$('listOverlay').classList.add('hidden')}
function renderTitleList(){
  if(!$('listBody'))return;
  $('listBody').className='poster-grid';
  $('listBody').onclick=null;
  const rows=(window._listRows||[]).filter(r=>_showDeleted||!Number(r.missing));
  const isSeries=r=>r.kind==='series'||r.item_type==='Series'||!!r.series_id;
  $('listBody').innerHTML=rows.length
    ?rows.map(r=>posterCard(r,window._listKind?window._listKind==='series':isSeries(r))).join('')
    :'<div class="empty" style="grid-column:1/-1">Нет данных</div>';
}
function renderUserTitles(){
  if(!$('userMovies'))return;
  const render=(id,rows,isSeries)=>{
    const list=(rows||[]).filter(r=>_userShowDeleted||!Number(r.missing));
    $(id+'Head').innerHTML=list.length
      ?`<div class="sec-head sub"><h3>${isSeries?'Сериалы':'Фильмы'}</h3><small>${list.length}</small></div>`:'';
    $(id).innerHTML=list.length
      ?list.map(r=>titleCard(r,isSeries)).join('')
      :'<div class="empty">Нет данных</div>';
  };
  render('userMovies',window._userMovies,false);
  render('userSeries',window._userSeries,true);
  requestAnimationFrame(initStripHints);
}
function renderUsers(rows){
  $('userGrid').innerHTML=rows.map(r=>{
    const name=r.user_name||'—',initial=esc(name.charAt(0).toUpperCase());
    const timed=Number(r.timed_plays)||0;
    const time=Number(r.plays)&&!timed?'—':shortHours(r.hours);
    const timeTitle=Number(r.plays)
      ?`Время известно для ${timed} из ${r.plays} просмотров`
      :'Просмотров нет';
    return `<div class="ucard" onclick="showDetail('user','${esc(r.user_id)}')">
      <div class="avatar"><span>${initial}</span><img src="${userImg(r.user_id,96)}" ${missing} alt=""></div>
      <div><div class="n">${esc(name)}</div><div class="s" title="${esc(timeTitle)}">${esc(r.plays)} просм. · ${esc(r.titles||0)} тайтл. · ${time}</div></div>
    </div>`}).join('');
}
const GLOBAL_USER_KEY='jw_global_user_v1';
function curUser(){return $('globalUser').value||''}
function withUser(url){
  const u=curUser();
  return u?url+(url.includes('?')?'&':'?')+'user_id='+encodeURIComponent(u):url;
}
function setGlobalUser(){
  const u=curUser();
  try{localStorage.setItem(GLOBAL_USER_KEY,u)}catch(e){}
  if(_histFilters.users&&_histFilters.users.length){
    _histFilters.users=[];saveHistFilters();
    document.querySelectorAll('#filterUsers input').forEach(x=>x.checked=false);
    syncFilterSummaries();
  }
  window._expanded=false;
  loadAll({resetHistory:true});loadWrapped();
}
function fillGlobalUsers(users){
  const sel=$('globalUser');
  let saved='';try{saved=localStorage.getItem(GLOBAL_USER_KEY)||''}catch(e){}
  const keep=saved||sel.value;
  sel.innerHTML='<option value="">Все пользователи</option>'+(users||[]).map(u=>
    `<option value="${esc(u.id)}">${esc(u.name)}</option>`).join('');
  sel.value=(users||[]).some(u=>u.id===keep)?keep:'';
}
const HIST_FILTER_KEY='jw_hist_filters_v2';
const HIST_GROUPS={users:'Пользователи',types:'Тип',devices:'Устройство'};
let _histFilters={users:[],types:[],devices:[]};
try{
  const saved=JSON.parse(localStorage.getItem(HIST_FILTER_KEY)||'null');
  if(saved&&typeof saved==='object')_histFilters={..._histFilters,...saved};
}catch(e){}
function saveHistFilters(){try{localStorage.setItem(HIST_FILTER_KEY,JSON.stringify(_histFilters))}catch(e){}}
function histFilterActive(group,value){return (_histFilters[group]||[]).includes(String(value))}
function syncFilterSummaries(){
  document.querySelectorAll('#histFilters .fchip').forEach(el=>{
    const group=el.dataset.group,n=(_histFilters[group]||[]).length;
    el.querySelector('summary').textContent=HIST_GROUPS[group]+(n?` · ${n}`:'');
  });
}
function setHistoryFilter(group,value,on){
  const list=new Set(_histFilters[group]||[]);
  on?list.add(String(value)):list.delete(String(value));
  _histFilters[group]=[...list];
  saveHistFilters();syncFilterSummaries();loadHistory({reset:true});
}
function resetHistoryFilters(){
  _histFilters={users:[],types:[],devices:[]};
  saveHistFilters();
  document.querySelectorAll('#histFilters input[type=checkbox]').forEach(x=>x.checked=false);
  syncFilterSummaries();loadHistory({reset:true});
}
async function loadHistoryFilters(){
  try{
    const meta=await api('/api/history/filters');
    fillGlobalUsers(meta.users);
    const menu=(id,items,group)=>{
      $(id).innerHTML=(items||[]).map(x=>{
        const value=typeof x==='string'?x:x.id;
        const label=typeof x==='string'?x:x.name;
        return `<label class="toggle"><input type="checkbox" data-group="${group}" value="${esc(value)}" ${histFilterActive(group,value)?'checked':''}>${esc(label)}</label>`;
      }).join('')||'<div class="empty">Нет данных</div>';
    };
    menu('filterUsers',meta.users,'users');
    menu('filterTypes',meta.types,'types');
    menu('filterDevices',meta.devices,'devices');
    document.querySelectorAll('#histFilters input[type=checkbox]').forEach(cb=>{
      cb.onchange=()=>setHistoryFilter(cb.dataset.group,cb.value,cb.checked);
    });
    syncFilterSummaries();
  }catch(e){}
}
let _historySig='';
let _historySeq=0;
async function loadHistory(options){
  options=options||{};
  const reset=!!options.reset;
  const seq=++_historySeq;
  const days=$('period').value;
  const p=new URLSearchParams({limit:'500'});
  if(days)p.set('days',days);
  (_histFilters.users||[]).forEach(v=>p.append('user_id',v));
  if((_histFilters.types||[]).length)p.set('type',_histFilters.types.join(','));
  (_histFilters.devices||[]).forEach(v=>p.append('device',v));
  let data;
  try{
    data=await api(withUser(`/api/history?${p}`));
  }catch(e){
    if(seq!==_historySeq)return;
    if(reset||!Array.isArray(window._history)){
      window._history=[];_historySig='';renderHistory();
    }
    return;
  }
  if(seq!==_historySeq)return;
  const sig=JSON.stringify(data);
  if(reset)window._expanded=false;
  if(!reset&&sig===_historySig)return;
  const y=window.scrollY;
  const nearBottom=!!window._expanded&&window.innerHeight+y>=document.documentElement.scrollHeight-2;
  window._history=data;
  _historySig=sig;
  renderHistory();
  if(nearBottom)window.scrollTo(0,document.documentElement.scrollHeight);
  else if(window.scrollY!==y)window.scrollTo(0,y);
}
function fullItemName(r){
  const name=r.item_name||'';
  if(r.item_type!=='Episode')return name;
  if(/ - [sS][0-9]+[eE][0-9]+ - /.test(name))return name;
  const se=(r.season_number!=null&&r.episode_number!=null)
    ?` - s${String(r.season_number).padStart(2,'0')}e${String(r.episode_number).padStart(2,'0')}`:'';
  return r.series_name?`${r.series_name}${se} - ${name}`:name;
}
function renderHistory(){
  const rows=window._expanded?(window._history||[]):(window._history||[]).slice(0,12);
  const more=$('moreBtn');
  if(!rows.length){
    $('histRows').innerHTML='<div class="empty">Нет данных</div>';
    if(more){more.classList.add('hidden');more.textContent=window._expanded?'Свернуть':'Показать ещё'}
    return;
  }
  if(more)more.classList.remove('hidden');
  $('histRows').innerHTML=rows.map(r=>{
    const source=r.source==='playback_reporting'?'Плагин':r.source==='jellyfin'?'Jellyfin':'Опрос';
    const pct=r.source==='poll'?`${Number(r.completion||0).toFixed(0)}%`:'—';
    const when=(r.complete&&r.ended_at)?r.ended_at:r.started_at;
    return `<div class="hrow" onclick="showDetail('item','${esc(r.item_id)}')">
      <img class="mini" src="${itemImg(r.item_id,80)}" ${missing} alt="">
      <div><div class="name">${esc(fullItemName(r))}${r.missing?' <span class="tag miss" title="Элемент удалён из медиатеки">нет в медиатеке</span>':''}</div><div class="sub">${clock(when)} · ${dur(r.played_seconds)} ${viewTags(r)}</div></div>
      <div><div class="name">${esc(r.user_name||'')}</div><div class="sub">${esc(r.device||'')}</div></div>
      <div class="sub">${dur(r.played_seconds)}</div>
      <div><span class="tag ${r.play_method==='Transcode'?'tr':'direct'}">${esc(r.play_method||'—')}</span>
        <span class="sub">${esc(pct)}</span></div>
      <div class="sub">${source}</div></div>`}).join('');
  if(more)more.textContent=window._expanded?'Свернуть':'Показать ещё';
}
function toggleHistory(){window._expanded=!window._expanded;renderHistory()}

function episodeCode(s){
  if(s.season_number==null||s.episode_number==null)return '';
  const pad=n=>String(n).padStart(2,'0');
  return `S${pad(s.season_number)}E${pad(s.episode_number)}`;
}
function episodePrefix(s){
  const code=episodeCode(s);
  return code?code+' · ':'';
}
function sessionTitle(s){
  if(s.series_name&&(s.item_type==='Episode'||s.season_number!=null)){
    return [s.series_name,episodeCode(s),s.item_name].filter(Boolean).join(' · ')||'—';
  }
  return episodePrefix(s)+(s.item_name||s.series_name||s.user_name||'—');
}
function sessionRow(s,showUser){
  const title=sessionTitle(s);
  const place=[s.device,s.client].filter(Boolean).join(' · ')||'н/д';
  const when=(s.complete&&s.ended_at)?s.ended_at:s.started_at;
  return `<div class="hrow session-row ${showUser?'with-user':'without-user'}">
    <div class="s-title"><div class="name">${esc(title)}</div><div class="sub">${clock(when)} ${viewTags(s)}</div></div>
    ${showUser?`<div class="sub s-user">${esc(s.user_name||'')}</div>`:''}
    <div class="s-method"><span class="tag ${s.play_method==='Transcode'?'tr':'direct'}">${esc(s.play_method||'н/д')}</span></div>
    <div class="sub s-place">${esc(place)}</div></div>${segLine(s)}`;
}
function renderUserSessions(){
  const all=window._userSessions||[];
  const expanded=window._userSessionsExpanded;
  const shown=expanded?all:all.slice(0,20);
  $('userSessions').innerHTML=shown.map(s=>sessionRow(s,false)).join('')||'<div class="empty">Нет сессий</div>';
  const more=$('userMore');
  more.classList.toggle('hidden',all.length<=20);
  more.textContent=expanded?'Свернуть':`Показать ещё ${all.length-20}`;
}
function toggleUserSessions(){window._userSessionsExpanded=!window._userSessionsExpanded;renderUserSessions()}

function closeDetail(){$('overlay').classList.add('hidden')}
async function showDetail(kind,id,queryOverride){
  try{
    const base=queryOverride||`${kind==='user'?'user_id':'item_id'}=${encodeURIComponent(id)}`;
    const d=await api(`/api/stats/${kind}?${base}${$('period').value?`&days=${$('period').value}`:''}`);
    if(d.error)throw new Error(localizeError(d.error_code,d.error));
    const isUser=kind==='user';
    const name=isUser?d.user.name:d.item.name;
    $('mtitle').innerHTML=isUser
      ?`<img class="mavatar" src="${userImg(d.user.id,96)}" onerror="this.remove()" alt="">${esc(name)}`
      :esc(name)+missBadge(d.item);
    // У эпизодов бэкдропа обычно нет, но есть Primary — используем его в шапке.
    const isEpisode=!isUser && d.item.type==='Episode';
    const backdrop=isUser?'':(isEpisode?itemImg(d.item.id,1200,'Primary'):itemImg(d.item.id,1200,'Backdrop'));
    const modal=document.querySelector('.modal');
    modal.classList.toggle('backdrop',!!backdrop);
    modal.classList.toggle('user',isUser);
    $('mhero').style.background=backdrop?`url('${backdrop}') center/cover`:'linear-gradient(135deg,var(--panel2),var(--panel))';
    const timeNote=isUser&&d.untimed_plays
      ?`<span class="mnote">учтено ${d.timed_plays} из ${d.plays}</span>`:'';
    const dc=isUser?(d.completion||{}):{};
    const dcDone=Number(dc.completed)||0,dcTotal=Number(dc.total)||0;
    const compNote=dcTotal?`<span class="mnote">${dcDone} из ${dcTotal}</span>`:'';
    const itemSize=!isUser?Number((d.item||{}).size_bytes)||0:0;
    $('mstats').innerHTML=isUser
      ?`<div><b>${d.plays}</b>просмотров</div>
        <div title="Суммарное время по просмотрам с известной длительностью"><b>${humanHours(d.watch_hours)}</b>время${timeNote}</div>
        <div><b>${d.titles_count}</b>тайтлов</div>
        <div title="Доля завершённых тайтлов"><b>${Number(dc.percent)||0}%</b>завершено${compNote}</div>
        <div><b>${isUser?esc(dateRu(d.last_activity)):'—'}</b>последняя активность</div>`
      :`<div><b>${d.plays}</b>просмотров</div><div><b>${d.viewers}</b>зрителей</div>`
        +(itemSize>0?`<div><b>${fmtBytes(itemSize)}</b>размер</div>`:'');
    let html='';
    if(isUser){
      html+='<div class="sec-head"><h2>Вкусы</h2><small>любимые жанры и десятилетия</small></div>';
      html+='<div class="taste-grid"><div class="taste-box"><div class="taste-title">Любимые жанры</div><div id="userGenres"></div></div>';
      html+='<div class="taste-box"><div class="taste-title">Любимые десятилетия</div><div id="userDecades"></div></div></div>';
      html+='<div class="sec-head"><h2>Что смотрел</h2><span class="spacer"></span>';
      html+='<label class="toggle inline"><input type="checkbox" class="user-show-deleted" onchange="setUserShowDeleted(this.checked)"> показывать удалённые</label></div>';
      html+='<div id="userMoviesHead"></div><div class="strip-shell"><div class="title-strip" id="userMovies"></div></div>';
      html+='<div id="userSeriesHead"></div><div class="strip-shell"><div class="title-strip" id="userSeries"></div></div>';
      html+='<div class="sec-head" style="margin-top:24px"><h2>Любимые актёры</h2><small>по числу тайтлов</small></div>';
      html+='<div class="strip-shell"><div class="actor-strip" id="userActors"></div></div>';
      html+='<div class="sec-head" style="margin-top:24px"><h2>Сессии</h2></div>';
      html+='<div class="hist" id="userSessions"></div>';
      html+='<button class="more" id="userMore" onclick="toggleUserSessions()"></button>';
    }else{
      const it=d.item||{};
      const bits=[];
      if(it.production_year)bits.push(esc(it.production_year));
      if(it.imdb_id)bits.push(`<a href="https://www.imdb.com/title/${esc(it.imdb_id)}/" target="_blank" rel="noopener">IMDb</a>`);
      if(it.tmdb_id)bits.push(`<a href="https://www.themoviedb.org/${it.type==='Movie'?'movie':'tv'}/${esc(it.tmdb_id)}" target="_blank" rel="noopener">TMDb ${esc(it.tmdb_id)}</a>`);
      if(it.tvdb_id)bits.push(`TVDB ${esc(it.tvdb_id)}`);
      if(bits.length)html+=`<div class="meta-line">${bits.join(' · ')}</div>`;
      if(it.run_seconds)html+=`<div class="meta-line">Продолжительность: ${esc(dur(it.run_seconds))}</div>`;
      if(it.overview)html+=`<p class="overview">${esc(it.overview)}</p>`;
      html+='<div class="sec-head"><h2>Зрители</h2></div><div class="user-grid">';
      html+=d.users.map(u=>`<div class="ucard" onclick="showDetail('user','${esc(u.user_id)}')">
        <div class="avatar"><span>${esc((u.user_name||'?').charAt(0).toUpperCase())}</span>
          <img src="${userImg(u.user_id,96)}" ${missing} alt=""></div>
        <div><div class="n">${esc(u.user_name||'')}</div><div class="s">${esc(u.plays)}×</div></div></div>`).join('');
      html+='</div>';
      html+='<div class="sec-head" style="margin-top:24px"><h2>Сессии</h2></div><div class="hist">';
      html+=d.sessions.map(s=>sessionRow(s,true)).join('');
      html+='</div>';
    }
    $('mcontent').innerHTML=html;
    syncDeletedChecks();
    if(isUser){
      _userShowDeleted=true;
      syncUserDeletedChecks();
      window._userDetailId=id;
      window._userMovies=d.movies||[];
      window._userSeries=d.series||[];
      renderUserTitles();
      renderUserTastes(d.favorite_genres||[],d.favorite_decades||[]);
      renderUserActors(d.actors||[]);
      window._userSessions=d.sessions||[];
      window._userSessionsExpanded=false;
      renderUserSessions();
    }
    $('overlay').classList.remove('hidden');
  }catch(e){alert('Ошибка деталей: '+e.message)}
}
$('overlay').addEventListener('click',e=>{if(e.target===$('overlay'))closeDetail()});
$('listOverlay').addEventListener('click',e=>{if(e.target===$('listOverlay'))closeList()});
$('settingsOverlay').addEventListener('click',e=>{if(e.target===$('settingsOverlay'))closeSettings()});
$('moreOverlay').addEventListener('click',e=>{if(e.target===$('moreOverlay'))closeMore()});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){closeDetail();closeList();closeSettings();closeMore();$('settings').classList.add('hidden')}});
const links=[...document.querySelectorAll('.nav a')];
const visibleSections=new Set();
const order=['live','overview','top','wrapped','people','history'];
const obs=new IntersectionObserver(es=>{
  es.forEach(x=>x.isIntersecting?visibleSections.add(x.target.id):visibleSections.delete(x.target.id));
  const id=order.find(x=>visibleSections.has(x));
  if(!id)return;
  links.forEach(a=>a.classList.toggle('active',a.getAttribute('href')==='#'+id));
  const a=links.find(a=>a.getAttribute('href')==='#'+id);
  const more=document.querySelector('.nav-more');
  if(more)more.classList.toggle('active',id==='wrapped'||id==='people');
  if(a)document.querySelector('.topbar h1').textContent=a.lastChild.textContent.trim();
},{rootMargin:'-20% 0px -70% 0px'});
order.forEach(id=>obs.observe($(id)));
applyTheme(_theme);renderSettings();renderLanguageSettings();renderAppVersion();applyBlocks();syncDeletedChecks();
if(location.pathname==='/actors'){
  document.body.classList.add('actors-page-on');
  loadDuplicates();
}else if(location.pathname==='/server'){
  document.body.classList.add('server-page-on');
  loadServer();setInterval(loadServer,15000);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)loadServer()});
}else if(location.pathname==='/library'){
  document.body.classList.add('library-page-on');
  loadLibrary();
  const reloadLibraryPage=()=>{if(_libraryTab==='keeper')loadKeeper();else loadLibrary();};
  setInterval(reloadLibraryPage,15000);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)reloadLibraryPage()});
}else{
  loadHistoryFilters().then(()=>{loadAll({resetHistory:true});loadWrapped();});
  setInterval(dashboardTick,DASH_LIVE_MS);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)loadAll()});
  window.addEventListener('online',()=>loadAll());
}
</script></body></html>
"""
