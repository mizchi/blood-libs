import { loadChecker } from './engine.js'
import { drawNetwork, highlight } from './graph.js'

const $ = id => document.getElementById(id)
const icon = name => '<svg aria-hidden="true"><use href="#' + name + '"/></svg>'
const values = { Old: 'old', New: 'new', Deleted: '削除済み' }
const phases = { Ready: '待機中', Staged: '一時 WAL を同期済み', Renamed: '置換済み', Blocked: '再オープン待ち', Unsynced: '親の同期を省略' }

let checker, report, timer
let step, all = false, selected = null
const narrow = matchMedia('(max-width: 630px)')
const last = () => report.steps.length
const violation = () => report.verdict === 'Violated'
const stateId = () => selected ?? report.path[step]

function actionInfo(action) {
  switch (action) {
    case undefined: return ['db','初期状態','初期状態','Init','キー x の初期値 old は WAL に保存されています。']
    case 'SyncTemp': return ['file','一時 WAL','一時 WAL を同期','SyncTemp','現在の値を一時ファイルに書き込み、ファイルの内容を同期します。']
    case 'Rename': return ['swap','置換済み','WAL を置き換え','Rename','新しい WAL に名前を付け替えます。電源断で元のファイルに戻る可能性があります。']
    case 'Finish': return violation()
      ? ['folder','同期なし','親ディレクトリの同期を省略','Finish','親ディレクトリを同期せずに、新しい WAL への追記を許可します。']
      : ['sync','同期済み','親ディレクトリを同期','Finish','ファイル名の変更を永続化し、新しい WAL への追記を許可します。']
    case 'CrashStable': return ['bolt','復旧後','電源断から復旧','CrashStable','最後に永続化されたファイルを開きます。']
    case 'CrashCurrent': return ['bolt','復旧後','新しい WAL で復旧','CrashCurrent','置換後のファイルから復旧します。']
    case 'Reopen': return ['db','再オープン','WAL を開き直す','Reopen','再オープン時に親ディレクトリを同期します。']
    case 'SyncError': return ['danger','同期失敗','同期失敗で追記を停止','SyncError','再オープンまで追加の書き込みを拒否します。']
    default: {
      const value = values[action.Write[0]]
      const label = action.Write[0] === 'Deleted' ? 'x を削除' : 'x に ' + value + ' を書き込み'
      return ['edit','書き込み完了', label, 'Write(' + action.Write[0] + ')', '更新を確定し、書き込みの成功を返します。']
    }
  }
}

function markGroup(active, inactive) {
  $(active).setAttribute('aria-pressed', 'true')
  $(inactive).setAttribute('aria-pressed', 'false')
}

function run(skipSync) {
  stop()
  try {
    report = checker(skipSync)
    document.documentElement.toggleAttribute('data-safe', !violation())
    if (skipSync) markGroup('unsafe','safe')
    else markGroup('safe','unsafe')
    $('verdict').innerHTML = violation() ? icon('danger') + '反例あり' : icon('check') + '違反なし'
    $('counts').textContent = report.states.length + ' 状態 · ' + report.edges.length + ' 遷移'
    $('scrub').max = last()
    $('workspace').hidden = false
    $('error').hidden = true
    $('engine').textContent = 'Wasm 実行中'
    $('engine').classList.add('running')
    buildPath()
    drawNetwork($('network'), report, inspect, narrow.matches)
    seek(step ?? last())
  } catch (error) { showError(error) }
}

function buildPath() {
  const route = $('route')
  const trace = $('trace')
  route.replaceChildren()
  trace.replaceChildren()
  for (const [i,id] of report.path.entries()) {
    const [symbol,title,label,code] = actionInfo(report.steps[i-1])
    const state = report.states[id]
    const value = values[state.current]
    const node = document.createElement('button')
    node.className = 'node'
    node.innerHTML = icon(symbol) + '<span class="id">S' + id + '</span><strong>' + title +
      '</strong><span class="value">x = <b class="' + value + '">' + value + '</b></span>'
    node.setAttribute('aria-label', 'ステップ ' + i + ' ' + title + ' x = ' + value)
    node.onclick = () => jump(i)
    route.append(node)
    if (i < last()) {
      const edge = document.createElement('span')
      edge.className = 'arrow ' + (i === 2 ? 'down' : i > 2 ? 'left' : '')
      route.append(edge)
    }

    const entry = document.createElement('button')
    entry.className = 'event'
    entry.innerHTML = '<span class="num">' + i + '</span><span><strong>' + label + '</strong><code>' + code + '</code></span>'
    entry.onclick = () => jump(i)
    trace.append(entry)
  }
}

function detail() {
  const state = report.states[stateId()]
  const end = step === last() && selected === null
  const lost = state.current !== state.acknowledged
  let [symbol,,title,,text] = actionInfo(report.steps[step-1])
  if (selected !== null) {
    symbol = 'db'
    title = 'S' + selected + ' · ' + phases[state.phase]
    text = '電源断で最後に同期したファイルに戻ると、x は ' + values[state.stable] + ' になります。'
  } else if (end) {
    symbol = lost ? 'danger' : 'check'
    title = lost ? '確定した値が失われました' : '確定した値が復旧しました'
    text = lost ? '親ディレクトリが未同期のため、電源断で古い WAL に戻りました。'
                : '親ディレクトリを同期したため、電源断後も新しい WAL が残りました。'
  } else if (state.current !== state.stable) {
    text = '書き込みは成功しましたが、電源断で古い WAL に戻ると、x は ' + values[state.stable] + ' になります。'
  }
  $('detail').classList.toggle('final', end)
  $('detail').innerHTML = '<span class="emblem">' + icon(symbol) + '</span><div><h3>' + title +
    '</h3><p>' + text + '</p></div><div class="metrics"><div>確定値<b>' +
    values[state.acknowledged] + '</b></div><em>' + (lost ? '≠' : '=') + '</em><div>' +
    (end ? '復旧値' : '現在値') + '<b>' + values[state.current] + '</b></div></div>'
}

function inspect(id) {
  stop()
  selected = id
  const choices = report.edges.filter(e => e.src === id)
  const trace = $('trace')
  $('traceTitle').textContent = 'S' + id + ' からの遷移'
  $('length').textContent = choices.length + ' 件'
  trace.replaceChildren()
  trace.classList.add('inspection')
  const back = document.createElement('button')
  back.className = 'return'
  back.textContent = '← トレースに戻る'
  back.onclick = () => { seek(step); $('all').focus() }
  trace.append(back)
  for (const {dst, action} of choices) {
    const button = document.createElement('button')
    button.className = 'outgoing'
    button.textContent = actionInfo(action)[3] + ' → S' + dst
    button.onclick = () => inspect(dst)
    trace.append(button)
  }
  if (!choices.length) trace.append('反例の検出時に探索を停止したため、次の遷移は未探索です。')
  highlight($('network'), report, step, selected)
  detail()
}

function seek(index) {
  if (selected !== null) {
    selected = null
    $('trace').classList.remove('inspection')
    buildPath()
  }
  step = index
  $('traceTitle').textContent = violation() ? '反例トレース' : '比較トレース'
  $('length').textContent = last() + ' ステップ'
  for (const selector of ['.node', '.event']) {
    document.querySelectorAll(selector).forEach((el,i) => el.setAttribute('aria-current', i === step ? 'true' : 'false'))
  }
  document.querySelectorAll('.arrow').forEach((edge,i) => {
    edge.classList.toggle('active', i === step-1)
    edge.classList.toggle('pending', i >= step)
  })
  if (all) highlight($('network'), report, step, null)
  $('scrub').value = step
  $('scrub').style.setProperty('--pct', (100*step/last()) + '%')
  $('progress').value = step + ' / ' + last()
  $('back').disabled = $('restart').disabled = step === 0
  $('forward').disabled = step === last()
  detail()
}

function setMode(showAll) {
  all = showAll
  if (all) markGroup('all','path')
  else markGroup('path','all')
  $('route').hidden = all
  $('network').toggleAttribute('hidden', !all)
  seek(step)
}

function stop() {
  clearTimeout(timer)
  timer = null
  $('toggle').setAttribute('aria-label','再生')
  $('toggle').innerHTML = icon('play') + '再生'
}

function jump(i) { stop(); seek(Math.max(0,Math.min(last(),i))) }
function play() {
  if (timer) return stop()
  seek(step === last() ? 0 : step)
  $('toggle').setAttribute('aria-label','一時停止')
  $('toggle').innerHTML = icon('pause') + '停止'
  function advance() {
    timer = setTimeout(() => {
      seek(step+1)
      if (step === last()) stop()
      else advance()
    }, 1400 / Number($('speed').value))
  }
  advance()
}

function showError(error) {
  $('workspace').hidden = true
  $('engine').textContent = 'Wasm 停止中'
  $('engine').classList.remove('running')
  $('error').textContent = '検査を開始できません。just model-web でビルドしてからページを再読み込みしてください。'
  $('error').hidden = false
  console.error(error)
}

narrow.addEventListener('change', () => {
  if (!report) return
  drawNetwork($('network'), report, inspect, narrow.matches)
  highlight($('network'), report, step, selected)
})
$('guide').onclick = () => { stop(); $('instructions').showModal() }
$('safe').onclick = () => run(false)
$('unsafe').onclick = () => run(true)
$('path').onclick = () => setMode(false)
$('all').onclick = () => setMode(true)
$('scrub').oninput = event => jump(Number(event.target.value))
$('toggle').onclick = play
$('restart').onclick = () => jump(0)
$('back').onclick = () => jump(step-1)
$('forward').onclick = () => jump(step+1)
document.addEventListener('keydown', e => {
  if ($('instructions').open || $('workspace').hidden || e.altKey || e.metaKey || e.ctrlKey || e.target.matches('input,select')) return
  if (e.key === 'ArrowLeft') jump(step-1)
  else if (e.key === 'ArrowRight') jump(step+1)
  else if (e.code === 'Space' && !e.target.closest('button,[role=button]')) play()
  else return
  e.preventDefault()
})

try {
  checker = await loadChecker()
  run(true)
} catch (error) { showError(error) }
