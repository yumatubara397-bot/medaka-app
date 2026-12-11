# -*- coding: utf-8 -*-
"""iPhoneで撮る流れを確かめる。
   ラベルにQRが入る → カメラにそのラベルを映すと商品が決まる → 撮って送る →
   パソコンが受け取って 編集前/品種_管理番号/ に入れる。"""
import time, os
from common import Browser, Report, APP

b = Browser(9460, 1200, 1000); r = Report()
b.ev("localStorage.clear()"); time.sleep(0.4)

ITEM = "{ variety:'幹之', rank:'特上', quantityText:'3ペア', controlNo:'MD-261211-001' }"

print("■ ラベルにQRが入り、その画像から読める")
b.ev("(async()=>{ await loadJsQr(); })()"); time.sleep(0.3)
r.expect("QRを読む部品が読み込める", b.ev("typeof window.jsQR === 'function'"), "jsqr.min.js")
r.check("QRの中身は MDK:管理番号", b.ev(f"labelQrText({ITEM})"), "MDK:MD-261211-001")
r.check("読んだ中身から管理番号を取り出せる", b.ev("parseLabelQr('MDK:MD-261211-001')"), "MD-261211-001")
r.check("よそのQRは無視する", b.ev("parseLabelQr('https://example.com/')"), "")
b.ev(f"""
window.__decodePng = async (b64) => {{
  const img = new Image();
  await new Promise(res => {{ img.onload = res; img.src = 'data:image/png;base64,' + b64; }});
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const x = c.getContext('2d'); x.drawImage(img, 0, 0);
  const q = jsQR(x.getImageData(0, 0, c.width, c.height).data, c.width, c.height);
  return {{ w: img.width, h: img.height, text: q ? q.data : '' }};
}};
window.__lines = fitLabelRows(labelLinesOf({ITEM}));
'ok'""")
for mm, dots in ((24, 128), (18, 108)):
    res = b.ev(f"(async()=>{{ const png = TepraWin.makePng(window.__lines, {dots}, labelQrRowsOf({ITEM}));"
               " return await window.__decodePng(png); })()")
    r.check(f"{mm}mmテープのラベルからQRが読める", (res if isinstance(res, dict) else {}).get("text"), "MDK:MD-261211-001")
plain = b.ev("(async()=>{ const png = TepraWin.makePng(window.__lines, 128, null);"
             " return await window.__decodePng(png); })()")
withqr = b.ev(f"(async()=>{{ const png = TepraWin.makePng(window.__lines, 128, labelQrRowsOf({ITEM}));"
              " return await window.__decodePng(png); })()")
r.expect("QRのぶんラベルが長くなる", withqr["w"] > plain["w"], f"{plain['w']} → {withqr['w']}px")
r.check("QRを切ったラベルにはQRが無い", plain["text"], "")
r.check("用品にはQRを入れない", b.ev("labelQrRowsOf({ controlNo:'G-1', kind:'goods' })"), None)
b.ev("setLabelQrOn(false)")
r.check("設定で切るとQRを入れない", b.ev(f"labelQrRowsOf({ITEM})"), None)
b.ev("setLabelQrOn(true)")

print("■ 印刷に渡すラベルにQRの升目が付く（Androidアプリにも同じものが届く）")
got = b.ev(f"""(async()=>{{
  const keep = TepraLink._send;
  let sent = null;
  TepraLink._send = async (labels) => {{ sent = labels; return {{ ok:true }}; }};
  await TepraLink.print([{ITEM}, {{ controlNo:'G-1', kind:'goods', variety:'餌' }}]);
  TepraLink._send = keep;
  return {{ n: sent.length, qr0: !!sent[0].qr, rows: sent[0].qr ? sent[0].qr.length : 0,
           cols: sent[0].qr ? sent[0].qr[0].length : 0, qr1: 'qr' in sent[1] }};
}})()""")
r.expect("魚のラベルにQRが付く", got["qr0"] and got["rows"] == got["cols"] and got["rows"] >= 21,
         f"{got['rows']}×{got['cols']}")
r.check("用品のラベルには付かない", got["qr1"], False)

print("■ テプラ用CSVにQRの列がある")
csv = b.ev(f"buildTepraCsv([{ITEM}])") or ""
head, row = csv.split("\r\n")[0], csv.split("\r\n")[1]
r.check("見出しの最後がQR", head.split(",")[-1], "QR")
r.check("中身は MDK:管理番号", row.split(",")[-1], "MDK:MD-261211-001")

print("■ パソコンでは iPhone の入口を出さない／フォルダを使えない端末では出す")
b.ev("switchTab('register')"); time.sleep(0.3)
r.expect("パソコンでは出ない", b.ev("document.getElementById('phoneCard').classList.contains('hidden')"), "hidden")
b.ev("window.__kind = FsLink.kind; FsLink.kind = () => 'none'; renderRegisterPanel(); 'ok'"); time.sleep(0.3)
r.expect("iPhoneなどでは出る", not b.ev("document.getElementById('phoneCard').classList.contains('hidden')"), "表示")
b.ev("FsLink.kind = window.__kind; 'ok'")

print("■ カメラにラベルを映すと、その商品の撮影になる")
# 本物のカメラの代わりに、ラベル画像を映し続ける動画を渡す
b.ev(f"""(async()=>{{
  const png = TepraWin.makePng(window.__lines, 128, labelQrRowsOf({ITEM}));
  const img = new Image();
  await new Promise(res => {{ img.onload = res; img.src = 'data:image/png;base64,' + png; }});
  const c = document.createElement('canvas'); c.width = 640; c.height = 480;
  const x = c.getContext('2d');
  window.__showLabel = false;
  const draw = () => {{
    x.fillStyle = '#7a8a99'; x.fillRect(0, 0, 640, 480);
    if(window.__showLabel) x.drawImage(img, 60, 160, img.width * 1.6, img.height * 1.6);
    requestAnimationFrame(draw);
  }};
  draw();
  const stream = c.captureStream(15);
  navigator.mediaDevices.getUserMedia = async () => stream;
  navigator.mediaDevices.enumerateDevices = async () => [];
}})()""")
b.ev("(async()=>{ await Cam.openPhone(); })()"); time.sleep(1.0)
r.expect("撮影画面が開く", not b.ev("document.getElementById('camDialog').classList.contains('hidden')"), "camDialog")
r.check("まだ商品は決まっていない", b.ev("Cam.item"), None)
r.check("QRを映すよう案内する", b.ev("document.getElementById('camNo').textContent"), "ラベルのQRを映してください")
r.expect("撮るボタンは押せない", b.ev("document.getElementById('camShoot').disabled"), "disabled")
r.expect("USBカメラの取り込みは出さない", b.ev("getComputedStyle(document.getElementById('camWatch')).display === 'none'"), "非表示")
b.ev("Cam.shoot(); 'ok'"); time.sleep(0.2)
r.check("QRの前に撮っても何も残らない", b.ev("Cam.pending.length"), 0)

b.ev("window.__showLabel = true; 'ok'")
for _ in range(40):
    if b.ev("!!Cam.item"): break
    time.sleep(0.1)
r.check("ラベルを映すと商品が決まる", b.ev("Cam.item && Cam.item.controlNo"), "MD-261211-001")
r.check("画面にも管理番号が出る", b.ev("document.getElementById('camNo').textContent"), "MD-261211-001")
r.expect("撮るボタンが押せるようになる", not b.ev("document.getElementById('camShoot').disabled"), "enabled")
r.expect("次の魚へのボタンが出る", not b.ev("document.getElementById('camNextQr').classList.contains('hidden')"), "表示")

print("■ 撮って送ると、GASに管理番号つきで届く")
b.ev("""window.__gas = []; window.__fail = 0;
postGas = async (body) => {
  window.__gas.push(body);
  if(body.action === 'phone_upload'){
    if(window.__fail > 0){ window.__fail--; return { ok:false, error:'混んでいます' }; }
    return { ok:true, id:'F' + window.__gas.length };
  }
  return { ok:true };
}; 'ok'""")
b.ev("(async()=>{ await Cam.shoot(); await Cam.shoot(); })()"); time.sleep(0.5)
r.check("2枚たまる", b.ev("Cam.pending.length"), 2)
r.check("ボタンは「送る」", b.ev("document.getElementById('camSave').textContent"), "📤 2枚を送る")
r.expect("送り先が出る", "パソコンへ送る（MD-261211-001）" in (b.ev("document.getElementById('camDest').textContent") or ""),
         b.ev("document.getElementById('camDest').textContent"))
b.ev("window.__fail = 1; 'ok'")
b.ev("(async()=>{ await Cam.saveAll(); })()"); time.sleep(0.5)
r.check("送れなかった1枚は手元に残る", b.ev("Cam.pending.length"), 1)
b.ev("(async()=>{ await Cam.saveAll(); })()"); time.sleep(0.5)
r.check("もう一度押すと送れる", b.ev("Cam.pending.length"), 0)
up = b.ev("window.__gas.filter(x => x.action === 'phone_upload').map(x => ({ no:x.controlNo, ext:x.ext, n:(x.data||'').length }))")
r.check("送った回数（失敗1回を含む）", len(up), 3)
r.expect("どれも管理番号つきのJPEG", all(u["no"] == "MD-261211-001" and u["ext"] == "jpg" and u["n"] > 1000 for u in up),
         str(up))

print("■ 次の魚へ進むと、またQRを読む（前のラベルが映ったままでも、すぐには読み直さない）")
b.ev("(async()=>{ await Cam.nextPhoneItem(); })()"); time.sleep(1.0)
r.check("前のラベルが映っていても商品は空のまま", b.ev("Cam.item"), None)
r.check("QRを映すよう案内に戻る", b.ev("document.getElementById('camNo').textContent"), "ラベルのQRを映してください")
r.expect("撮るボタンはまた押せない", b.ev("document.getElementById('camShoot').disabled"), "disabled")
for _ in range(50):
    if b.ev("!!Cam.item"): break
    time.sleep(0.1)
r.check("少し待つと同じラベルでも読める（撮り足したいとき）", b.ev("Cam.item && Cam.item.controlNo"), "MD-261211-001")
b.ev("(async()=>{ await Cam.close(); })()"); time.sleep(0.3)
r.expect("閉じると画面が消える", b.ev("document.getElementById('camDialog').classList.contains('hidden')"), "hidden")
r.check("閉じるとiPhoneの動きも終わる", b.ev("Cam.remote"), False)
r.expect("ふつうの撮影ではUSBカメラの取り込みが戻る",
         b.ev("!document.getElementById('camDialog').classList.contains('phone')"), "phone 外れる")

print("■ パソコンが受け取って、商品のフォルダへ入れる")
b.ev(r"""
function fakeDir(name, files){
  files = files || {};
  return { kind:'directory', name:name, _files:files,
    async getFileHandle(n, o){
      if(!(n in files)){ if(!o||!o.create){ const e=new Error('nf'); e.name='NotFoundError'; throw e; } files[n]=null; }
      return { async createWritable(){ return { async write(b){ files[n]=b; }, async close(){} }; },
               async getFile(){ return files[n]; } };
    },
    entries(){ const l=Object.entries(files); let i=0;
      return { [Symbol.asyncIterator](){return this;},
        async next(){ return i<l.length ? {value:[l[i][0], {kind:'file', name:l[i++][0]}], done:false} : {done:true}; } }; }
  };
}
window.__dir = fakeDir('幹之_MD-261211-001', { 'MD-261211-001_01.jpg': new Blob(['old']) });
window.__asked = [];
fsEnsureFolder = async (item) => { window.__asked.push(item.controlNo); return window.__dir; };
saveRegItems([{ variety:'幹之', rank:'特上', quantityText:'3ペア', controlNo:'MD-261211-001' }]);
window.__gas = [];
postGas = async (body) => {
  window.__gas.push(body);
  if(body.action === 'phone_list') return { ok:true, files:[
    { id:'A1', controlNo:'MD-261211-001', ext:'jpg' },
    { id:'A2', controlNo:'MD-261211-001', ext:'jpg' },
    { id:'B1', controlNo:'XX-999', ext:'jpg' } ] };
  if(body.action === 'phone_get') return { ok:true, data: btoa('photo-' + body.id) };
  return { ok:true };
};
'ok'""")
n = b.ev("(async()=>{ return await PhoneIn.pull(false); })()")
r.check("登録のある2枚を受け取る", n, 2)
r.check("今ある写真の続きの番号で入る", b.ev("Object.keys(window.__dir._files).sort().join(',')"),
        "MD-261211-001_01.jpg,MD-261211-001_02.jpg,MD-261211-001_03.jpg")
r.check("中身も届いた写真", b.ev("(async()=>{ return await window.__dir._files['MD-261211-001_03.jpg'].text(); })()"), "photo-A2")
r.check("入れたものだけ片づけを頼む",
        b.ev("window.__gas.filter(x => x.action === 'phone_done').map(x => x.ids.join()).join(',')"), "A1,A2")
r.check("登録の無い番号は取りに行かない",
        b.ev("window.__gas.filter(x => x.action === 'phone_get').map(x => x.id).join(',')"), "A1,A2")
r.expect("登録の無い番号を知らせる", "XX-999" in (b.ev("document.getElementById('toast').textContent") or ""),
         b.ev("document.getElementById('toast').textContent"))

b.ev("postGas = async () => ({ ok:false, error:'このGASは action=\"phone_list\" に未対応です' }); 'ok'")
r.check("GASが古くても静かに終わる（編集タブを開くたびに走るため）", b.ev("(async()=>{ return await PhoneIn.pull(true); })()"), 0)
b.ev("window.__kind = FsLink.kind; FsLink.kind = () => 'android'; 'ok'")
r.check("Androidアプリでは受け取らない", b.ev("(async()=>{ return await PhoneIn.pull(false); })()"), 0)
b.ev("FsLink.kind = window.__kind; 'ok'")

print("■ 設定タブの「iPhoneにつなぐQR」")
url = b.ev("phoneLinkUrl()") or ""
r.expect("公開している場所を開く", url.startswith("https://yumatubara397-bot.github.io/medaka-app/#gas="), url[:60])
b.ev("switchTab('settings'); document.getElementById('btnPhoneLink').click(); 'ok'"); time.sleep(0.3)
r.expect("QRが出る", not b.ev("document.getElementById('phoneLinkBox').classList.contains('hidden')"), "表示")
read = b.ev("""(() => { const c = document.getElementById('phoneLinkQr');
  const q = jsQR(c.getContext('2d').getImageData(0, 0, c.width, c.height).data, c.width, c.height);
  return q ? q.data : ''; })()""")
r.check("画面のQRを読むとそのURL", read, url)

print("■ そのQRで開くと、同じGASを覚える")
b.send("Page.navigate", {"url": "file://" + APP + "?from=qr#gas=" + "https%3A%2F%2Fscript.google.com%2Fmacros%2Fs%2FTEST%2Fexec"})
time.sleep(0.3)
b._wait_until_ready()
time.sleep(0.8)
r.check("GASのURLを覚える", b.ev("localStorage.getItem('medaka_gas_url')"), "https://script.google.com/macros/s/TEST/exec")
r.check("アドレスから #gas は消える", b.ev("location.hash"), "")
r.expect("知らせが出る", "同じ送り先" in (b.ev("document.getElementById('toast').textContent") or ""),
         b.ev("document.getElementById('toast').textContent"))

b.close(); r.finish()
