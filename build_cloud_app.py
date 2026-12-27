#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建「零花」云端统一应用（同源：Auth + 目录数据 + 反馈 + 订阅）。

- 目录数据：由平台库导出为同源静态 JSON（activities / multi_clusters），
  避免把近 4000 条公开快照重复迁移进云数据库。
- 用户数据：feedback / subscriptions 走 WorkBuddy Cloud Database + RLS，
  仅登录态可读写本人数据。
- 前端源码仍以 frontend/index.html 为唯一真源，本脚本注入 SDK、鉴权栏和 db 兼容层。
"""
import json
import sys
from pathlib import Path

ROOT = Path("/Users/lr/project9/.workbuddy/build/wool-app")
sys.path.insert(0, "/Users/lr/project9/.零花-情报.ref")
from pipeline_health import query_all, MAIN_DB, MULTI_DB  # noqa: E402

PUBLIC_CONFIG = {
    "endpoint": "https://linghua-yangmao.app.workbuddy.host",
    "oauthRelayBaseUrl": "https://www.workbuddy.cn/v2/as/genie-baas/oauth",
    "publishableKey": "wbpk_QwHfYW4HDmR0panbAf04TH_ekp6O47LwK0kU2zxW7hx2s5Yb9Epjuki",
}

ACT_COLS = ["id", "bank", "name", "welfare", "grade", "tier", "threshold", "amount",
            "freq", "slot", "deadline", "deadline_day", "status", "src", "region",
            "desc", "entry", "snapshot", "record_id", "group"]
MULTI_COLS = ["id", "title", "url", "score", "tier", "source", "sources", "n_src",
              "n_votes", "n_items", "snapshot", "in_main", "invalid", "consensus", "record_id"]

AUTH_CSS = """
.cloud-authbar{position:sticky;top:0;z-index:80;background:var(--card);border-bottom:1px solid var(--line);padding:8px 14px;display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;box-shadow:0 1px 6px rgba(16,24,40,.04)}
.cloud-authbar .ca-left{display:flex;align-items:baseline;gap:8px;font-size:13px}
.cloud-authbar .ca-left b{font-size:15px}
.cloud-authbar .ca-left span{color:var(--sub);font-size:11.5px}
.cloud-authbar .ca-right{display:flex;align-items:center;gap:8px}
.cloud-authbar button,.ca-panel button{border:1px solid var(--line);background:#fff;border-radius:8px;padding:5px 12px;font-size:12.5px;cursor:pointer;color:var(--ink)}
.cloud-authbar button.primary,.ca-panel button.primary{background:var(--accent);border-color:var(--accent);color:#fff}
.cloud-authbar button:disabled,.ca-panel button:disabled{opacity:.55;cursor:not-allowed}
.ca-chip{font-size:11.5px;color:var(--tier-sure);background:var(--tier-sure-bg);border-radius:999px;padding:3px 9px}
.ca-panel{max-width:832px;margin:10px auto -6px;padding:12px 14px;background:var(--card);border:1px solid var(--line);border-radius:12px}
.ca-panel h3{font-size:13px;margin:0 0 8px}
.ca-row{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:6px}
.ca-row input{flex:1;min-width:140px;border:1px solid var(--line);border-radius:8px;padding:7px 10px;font-size:13.5px;outline:none}
.ca-row input:focus{border-color:var(--accent)}
.ca-err{color:var(--accent);font-size:12px;min-height:16px}
.ca-msg{color:var(--tier-sure);font-size:12px;min-height:16px}
.ca-div{display:flex;align-items:center;gap:8px;color:var(--sub);font-size:11.5px;margin:6px 0}
.ca-div:before,.ca-div:after{content:"";flex:1;height:1px;background:var(--line)}
"""

AUTH_HTML = """
<div class="cloud-authbar">
  <div class="ca-left"><b>零花</b><span id="caStatus">未登录 · 公开目录可直接浏览，反馈与订阅登录后云同步</span></div>
  <div class="ca-right">
    <span class="ca-chip" id="caUser" hidden></span>
    <button type="button" class="primary" id="caLogin">登录 / 注册</button>
    <button type="button" id="caLogout" hidden>退出</button>
  </div>
</div>
<section class="ca-panel" id="caPanel" hidden>
  <h3>登录 / 注册 <span style="font-weight:400;color:var(--sub);font-size:11.5px">手机号验证码或微信授权，同一入口自动区分新老用户</span></h3>
  <div class="ca-row">
    <input id="caPhone" type="tel" inputmode="numeric" maxlength="11" placeholder="11 位手机号" autocomplete="tel">
    <button type="button" id="caSend">获取验证码</button>
  </div>
  <div class="ca-err" id="caPhoneErr"></div>
  <div class="ca-row">
    <input id="caCode" type="text" inputmode="numeric" maxlength="8" placeholder="短信验证码" autocomplete="one-time-code">
    <button type="button" class="primary" id="caSubmit">登录 / 注册</button>
  </div>
  <div class="ca-err" id="caErr"></div>
  <div class="ca-div">或</div>
  <button type="button" id="caWechat">使用微信登录</button>
  <div class="ca-msg" id="caMsg"></div>
</section>
"""

# 注入到前端 IIFE 开头，替换 window.__SMART_PAGE__.database
ADAPTER_JS = """
var PUBLIC_CONFIG = __PUBLIC_CONFIG__;
if (!window.WorkBuddyCloud || !window.WorkBuddyCloud.createWorkBuddyCloud) {
  document.getElementById('err').hidden = false;
  document.getElementById('err').textContent = '云服务 SDK 加载失败，请检查网络后刷新。';
  throw new Error('WorkBuddyCloud SDK unavailable');
}
var cloud = window.WorkBuddyCloud.createWorkBuddyCloud(PUBLIC_CONFIG);
var AUTH = cloud.auth, DB = cloud.database;
var sessionUser = null;
var pendingOtp = null, resendLeft = 0, resendTimer = null;
var STATIC = { activities: [], multi: [] };
var DATABASE_ID = "PgNNNketlexgRfDNazmTnP";
var SUB_DB_ID = "baV9jPtoA8iJs1zybS0hMR";
var MULTI_DB_ID = "UakUgbH9H907MFNgiPfEhS";
var FB_DB_ID = "IVYyQAsREvQmWuTCOeyvnm";

var staticReady = Promise.all([
  fetch('./data/activities.json').then(function (r) { if (!r.ok) throw new Error('activities'); return r.json(); })
    .then(function (a) { STATIC.activities = a; }),
  fetch('./data/multi_clusters.json').then(function (r) { if (!r.ok) throw new Error('multi'); return r.json(); })
    .then(function (a) { STATIC.multi = a; })
]);

function caErrText(e) {
  if (!e) return '操作失败，请重试';
  if (e.kind === 'network' || /network|fetch/i.test(String(e.message || ''))) return '网络异常，请检查连接后重试';
  if (e.kind === 'unauthenticated' || /401|unauthenticated/i.test(String(e.message || ''))) return '登录已失效，请重新登录';
  return String(e.message || '操作失败，请重试');
}
function caRenderUser(u) {
  sessionUser = u || null;
  document.getElementById('caUser').hidden = !u;
  document.getElementById('caLogin').hidden = !!u;
  document.getElementById('caLogout').hidden = !u;
  document.getElementById('caPanel').hidden = true;
  if (u) {
    document.getElementById('caUser').textContent = u.name ? ('已登录 · ' + u.name) : '已登录';
    document.getElementById('caStatus').textContent = '已登录 · 反馈与订阅云端同步，仅本人可见';
  } else {
    document.getElementById('caStatus').textContent = '未登录 · 公开目录可直接浏览，反馈与订阅登录后云同步';
  }
}
function caRestore() {
  return AUTH.getSession().then(function (r) {
    caRenderUser(r.error ? null : (r.data && r.data.session ? r.data.session.user : null));
    return r;
  });
}
function caContinueStartup() { caRestore(); }
function caRestoreAuth() {
  var url = new URL(location.href);
  if (!url.searchParams.has('code') && !url.searchParams.has('error')) { caContinueStartup(); return; }
  var provider = url.searchParams.get('provider');
  if (provider !== 'wechat' && provider !== 'workbuddy') {
    document.getElementById('caPanel').hidden = false;
    document.getElementById('caErr').textContent = '授权回调缺少有效的登录方式，请重新登录。';
    return;
  }
  var handler = provider === 'workbuddy' ? AUTH.handleWorkBuddyCallback : AUTH.handleWechatWebCallback;
  if (typeof handler !== 'function') {
    document.getElementById('caPanel').hidden = false;
    document.getElementById('caErr').textContent = '暂时无法使用此方式登录，请稍后重试。';
    return;
  }
  handler.call(AUTH).then(function (r) {
    if (r.error) {
      document.getElementById('caPanel').hidden = false;
      document.getElementById('caErr').textContent = caErrText(r.error);
      return;
    }
    if (r.data && r.data.session) {
      ['code', 'state', 'provider'].forEach(function (k) { url.searchParams.delete(k); });
      history.replaceState(null, '', url.pathname + url.search + url.hash);
      caRenderUser(r.data.session.user || null);
    } else { caContinueStartup(); }
  });
}

var db = (function () {
  function paginate(rows, o) {
    var off = Number(o.startCursor || 0) || 0;
    var size = Number(o.pageSize || 200) || 200;
    var slice = rows.slice(off, off + size);
    var fields = o.fields && o.fields.length ? o.fields : null;
    var items = fields ? slice.map(function (r) {
      var x = {};
      fields.forEach(function (f) { x[f] = r[f]; });
      return x;
    }) : slice;
    return {
      results: items,
      hasMore: off + slice.length < rows.length,
      nextCursor: String(off + slice.length)
    };
  }
  function mapSub(r) {
    var spec = {};
    try { spec = JSON.parse(r.activity_id || '{}'); } catch (e) {}
    return {
      id: r.id, record_id: r.id, sid: spec.sid || ('sub_' + r.id),
      bank: spec.bank || '', tier: spec.tier || '', keyword: spec.keyword || '',
      days_ahead: r.days_ahead, created: String(r.created_at || '').slice(0, 10), active: 1
    };
  }
  return {
    query: function (o) {
      if (o.databaseId === SUB_DB_ID) {
        if (!sessionUser) return Promise.resolve({ results: [], hasMore: false });
        return DB.from('subscriptions').select('id, activity_id, days_ahead, created_at')
          .order('created_at', { ascending: false }).limit(100)
          .then(function (r) {
            if (r.error) return { results: [], hasMore: false };
            return { results: (r.data || []).map(mapSub), hasMore: false };
          });
      }
      return staticReady.then(function () {
        return paginate(o.databaseId === MULTI_DB_ID ? STATIC.multi : STATIC.activities, o);
      });
    },
    addRecord: function (o) {
      if (!sessionUser) {
        document.getElementById('caStatus').textContent = '登录后可将反馈与订阅同步到云端（仅本人可见）';
        return Promise.reject(new Error('not login'));
      }
      var p = o.properties || {};
      var val = function (k) { return p[k] && p[k].text != null ? p[k].text : (p[k] && p[k].number); };
      if (o.databaseId === FB_DB_ID) {
        return DB.from('feedback').insert({
          kind: val('kind'), item_id: val('id'), title: val('title'),
          ts: val('ts'), weight: 1, owner_name: sessionUser.name || null
        }).select('id');
      }
      if (o.databaseId === SUB_DB_ID) {
        return DB.from('subscriptions').insert({
          activity_id: JSON.stringify({ sid: val('sid'), bank: val('bank'), tier: val('tier'), keyword: val('keyword') }),
          days_ahead: Number(val('days_ahead')) || 3,
          owner_name: sessionUser.name || null
        }).select('id');
      }
      return Promise.reject(new Error('unsupported write'));
    },
    deleteRecord: function (o) {
      if (o.databaseId === SUB_DB_ID && sessionUser) {
        return DB.from('subscriptions').delete().eq('id', Number(o.recordId)).select('id');
      }
      return Promise.reject(new Error('not login'));
    },
    getSchema: function () { return staticReady.then(function () { return {}; }); },
    onUpdated: function () {}
  };
})();
"""

AUTH_JS = """
(function () {
  var $ = function (id) { return document.getElementById(id); };
  function clearErr() { $('caErr').textContent = ''; $('caPhoneErr').textContent = ''; $('caMsg').textContent = ''; }
  $('caLogin').addEventListener('click', function () { clearErr(); $('caPanel').hidden = false; $('caPhone').focus(); });
  $('caLogout').addEventListener('click', function () {
    AUTH.signOut().then(function (r) {
      if (r.error) { $('caErr').textContent = caErrText(r.error); return; }
      caRenderUser(null);
    });
  });
  $('caPhone').addEventListener('input', function () { $('caPhoneErr').textContent = ''; });
  $('caSend').addEventListener('click', function () {
    clearErr();
    var phone = $('caPhone').value.trim();
    if (!/^1\\d{10}$/.test(phone)) { $('caPhoneErr').textContent = '请输入正确的 11 位手机号'; return; }
    if (resendLeft > 0) return;
    $('caSend').disabled = true;
    AUTH.sendOtp({ phone: phone }).then(function (r) {
      $('caSend').disabled = false;
      if (r.error) { $('caErr').textContent = caErrText(r.error); return; }
      pendingOtp = { phone: phone, verificationId: r.data.verificationId, isExistingUser: r.data.isExistingUser };
      $('caMsg').textContent = '验证码已发送，请填写后提交';
      resendLeft = 60;
      resendTimer = setInterval(function () {
        resendLeft--;
        $('caSend').textContent = resendLeft > 0 ? (resendLeft + 's 后重发') : '获取验证码';
        if (resendLeft <= 0) clearInterval(resendTimer);
      }, 1000);
    });
  });
  $('caSubmit').addEventListener('click', function () {
    clearErr();
    var phone = $('caPhone').value.trim(), token = $('caCode').value.trim();
    if (!pendingOtp || pendingOtp.phone !== phone) { $('caErr').textContent = '请先获取当前手机号的验证码'; return; }
    if (!token) { $('caErr').textContent = '请输入验证码'; return; }
    $('caSubmit').disabled = true;
    AUTH.verifyOtp({ phone: pendingOtp.phone, verificationId: pendingOtp.verificationId,
                     isExistingUser: pendingOtp.isExistingUser, token: token }).then(function (r) {
      $('caSubmit').disabled = false;
      if (r.error) { $('caErr').textContent = caErrText(r.error); return; }
      pendingOtp = null; $('caCode').value = ''; $('caMsg').textContent = '';
      caRenderUser(r.data && r.data.user ? r.data.user : (r.data && r.data.session ? r.data.session.user : null));
    });
  });
  $('caWechat').addEventListener('click', function () {
    clearErr();
    var back = new URL(location.href);
    back.pathname = '/';
    ['code', 'state', 'provider'].forEach(function (k) { back.searchParams.delete(k); });
    AUTH.signInWithOAuth({ provider: 'wechat', redirectTo: back.toString() }).then(function (r) {
      if (r.error) { $('caErr').textContent = caErrText(r.error); return; }
      if (r.data && r.data.url) location.assign(r.data.url);
    });
  });
  AUTH.onAuthStateChange(function (event, sess) {
    if (event === 'SIGNED_OUT') caRenderUser(null);
    else if (sess && sess.user) caRenderUser(sess.user);
  });
  document.addEventListener('DOMContentLoaded', caRestoreAuth);
})();
"""


def main():
    if not (ROOT / "data").exists():
        (ROOT / "data").mkdir()
    main_rows = query_all(MAIN_DB)
    multi_rows = query_all(MULTI_DB)
    main_rows.sort(key=lambda r: str(r.get("id") or ""))
    multi_rows.sort(key=lambda r: str(r.get("id") or ""))
    (ROOT / "data" / "activities.json").write_text(
        json.dumps([{c: r.get(c) for c in ACT_COLS} for r in main_rows], ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")
    (ROOT / "data" / "multi_clusters.json").write_text(
        json.dumps([{c: r.get(c) for c in MULTI_COLS} for r in multi_rows], ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    src = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    old = "var db = window.__SMART_PAGE__ && window.__SMART_PAGE__.database;"
    assert src.count(old) == 1, "frontend db binding changed"
    src = src.replace(
        '</head>',
        '<script src="https://cdn.jsdelivr.net/npm/@tencent-ai/workbuddy-cloud-sdk@dev/lib/index.global.js"></script>\n</head>', 1)
    src = src.replace('</style>', AUTH_CSS + '\n</style>', 1)
    meta = (
        '<meta name="description" content="零花 · 羊毛筛选台：每日汇总银行立减金、话费、红包等零成本活动，按可领优先级排序，标注入口与截止日。">\n'
        '<meta property="og:title" content="零花 · 羊毛筛选台">\n'
        '<meta property="og:description" content="今天还能领什么？立减金/话费/红包优先，入口与截止一目了然。">\n'
        '<meta name="theme-color" content="#b4232a">\n'
        '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 100 100%27%3E%3Crect width=%27100%27 height=%27100%27 rx=%2722%27 fill=%27%23b4232a%27/%3E%3Ctext x=%2750%27 y=%2769%27 font-size=%2758%27 text-anchor=%27middle%27 fill=%27white%27%3E%E9%9B%B6%3C/text%3E%3C/svg%3E">\n'
    )
    src = src.replace('<title>零花 · 羊毛筛选台</title>', '<title>零花 · 羊毛筛选台</title>\n' + meta, 1)
    old_ai = """    if (wb && typeof wb.launchWorkBuddy === 'function') {
      wb.launchWorkBuddy({ prompt: prompt }).then(function () {
        nlShow('已唤起 WorkBuddy Agent 深挖「' + raw + '」，请在对话中查看它的查询结果。', true);
      }).catch(function () {
        nlShow('唤起 Agent 失败，可把问题直接发到对话里让我查库。', false);
      });
    } else {
      nlShow('当前环境不支持唤起 Agent（需在 WorkBuddy 内打开本页）；本地解析仍可直接用。', false);
    }"""
    new_ai = """    var done = function (ok) {
      nlShow(ok ? '已复制问题，可粘贴到 WorkBuddy 对话中继续深挖；本地解析仍可直接用。' : '当前页面不能直接唤起 Agent：可复制问题到 WorkBuddy 对话中查询；本地解析仍可直接用。', ok);
    };
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(prompt).then(function () { done(true); }, function () { done(false); });
      } else { done(false); }
    } catch (e) { done(false); }"""
    assert src.count(old_ai) == 1, "askAI block changed"
    src = src.replace(old_ai, new_ai, 1)
    src = src.replace('复杂问题可唤起 Agent 深挖', '复杂问题可复制去 WorkBuddy 深挖', 1)
    src = src.replace('「Agent 深挖」唤起 WorkBuddy 查询云端库。', '「Agent 深挖」复制问题到 WorkBuddy 查询云端库。', 1)
    adapter = ADAPTER_JS.replace("__PUBLIC_CONFIG__", json.dumps(PUBLIC_CONFIG, ensure_ascii=False))
    inject = '<body>\n' + AUTH_HTML + '\n<script>\n' + adapter + '\n</script>\n<script>\n' + AUTH_JS + '</script>\n'
    src = src.replace('<body>\n', inject, 1)
    src = src.replace(old, '/* db 兼容层由上方全局脚本提供 */', 1)
    (ROOT / "index.html").write_text(src, encoding="utf-8")
    print(f"OK main={len(main_rows)} multi={len(multi_rows)} html={len(src)}")


if __name__ == "__main__":
    main()
