// Keep equivalent phases in columns. A failed recovery belongs at the far right.
function column(s) {
  if (s.current !== s.acknowledged) return 5
  if (s.stable !== s.current) return 4
  return {Ready: 0, Staged: 1, Renamed: 2, Blocked: 3, Unsynced: 3}[s.phase]
}

function positions(states, portrait) {
  const counts = []
  const columns = states.map(column)
  for (const col of columns) counts[col] = (counts[col] || 0) + 1
  const used = counts.map(() => 0)
  return columns.map(col => {
    const axis = col / (counts.length-1)
    const cross = (used[col]++ + .5) / counts[col]
    return portrait
      ? {x: 5 + 354*cross, y: 50 + 405*axis}
      : {x: 66 + 660*axis, y: 20 + 370*cross}
  })
}

function line(a,b,portrait) {
  const dx = b.x - a.x, dy = b.y - a.y
  if (!dx && !dy) return 'M'+(a.x-15)+' '+(a.y-11)+'c-24 -33 54 -33 30 -1'
  const length = Math.hypot(dx,dy)
  const ux = dx/length, uy = dy/length
  const backwards = portrait ? dy < 0 : dx < 0
  const sameColumn = portrait ? dy === 0 : dx === 0
  const direction = portrait ? (a.x+b.x > 360 ? -1 : 1) : (a.y+b.y > 410 ? 1 : -1)
  const bend = backwards ? direction*Math.min(146,length*.38) : sameColumn ? length*.22 : 0
  const cx = (a.x+b.x)/2 - uy*bend, cy = (a.y+b.y)/2 + ux*bend
  const rad = Math.atan2(b.y-cy,b.x-cx)
  return 'M'+a.x+' '+a.y+'Q'+cx+' '+cy+' '+(b.x-23*Math.cos(rad))+' '+(b.y-23*Math.sin(rad))
}

export function drawNetwork(svg,report,onSelect,portrait) {
  const pos = positions(report.states,portrait)
  svg.setAttribute('viewBox',portrait ? '0 0 364 490' : '0 0 792 410')
  const markers = [['normal','#a1adbf'],['chosen','var(--accent)']].map(([id,fill]) =>
    '<marker id="'+id+'" orient="auto" markerWidth="6" markerHeight="6" refX="5" refY="3"><path d="M0 0 6 3 0 6Z" stroke="none" fill="'+fill+'"/></marker>')
  const edges = report.edges.map(({src,dst}) => '<path class="transition" d="'+line(pos[src],pos[dst],portrait)+'"/>')
  const nodes = pos.map(({x,y}, i) => '<g role="button" tabindex="0" aria-label="状態 S'+i+'" transform="translate('+x+' '+y+')"><circle r="20"/><text y="4">S'+i+'</text></g>')
  svg.innerHTML = '<defs>'+markers.join('')+'</defs>'+edges.join('')+nodes.join('')
  svg.querySelectorAll('g').forEach((node,id) => {
    node.onclick = () => onSelect(id)
    node.onkeydown = event => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault()
        onSelect(id)
      }
    }
  })
}

export function highlight(svg, report, step, selected) {
  const current = selected ?? report.path[step]
  const path = report.path.slice(0,step+1)
  const related = new Set([current])
  svg.querySelectorAll('.transition').forEach((edge,i) => {
    const {src,dst,action} = report.edges[i]
    const active = selected !== null ? src === selected :
      path.some((id,j) => id === src && path[j+1] === dst &&
        JSON.stringify(report.steps[j]) === JSON.stringify(action))
    if (active) related.add(dst)
    edge.classList.toggle('on',active)
  })
  svg.querySelectorAll('g').forEach((node,i) => {
    node.classList.toggle('on', selected === null ? path.includes(i) : related.has(i))
    node.setAttribute('aria-pressed', String(i === current))
  })
}
