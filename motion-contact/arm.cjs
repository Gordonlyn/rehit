// Local coordinates: forward, player's left, up. No frame or file persistence.
function validate(rows) {
  if (!Array.isArray(rows) || rows.length !== 176) throw Error('需要 176 个采样点')
  for (const row of rows) {
    if (!Array.isArray(row) || row.length !== 7 ||
        !row.every(x => Number.isFinite(x) && Math.abs(x) <= 1.001) ||
        row[3] < 0 || [0,4].some(j => Math.hypot(...row.slice(j,j+3)) < .05))
      throw Error('方向或伸展比例无效')
  }
  return rows
}
function synthetic() {
  return Array.from({length:176}, (_,i) => {
    const a = 1.1*Math.tanh((i-115)/22)
    return [Math.sin(a),-.55,-Math.cos(a),.85,Math.cos(a),-.48,Math.sin(a)]
  })
}
function applyArm(rows,t,angle,shoulder,elbow,wrist,weight) {
  if (!rows || weight <= 0) return
  const k=Math.max(0,Math.min(175,(t+1.2)*100)), i=Math.floor(k)
  const row=rows[i].map((v,j)=>v+((rows[i+1]||rows[i])[j]-v)*(k-i))
  function direct(segment,j) {
    const x=row[j], y=row[j+1], c=Math.cos(angle), s=Math.sin(angle)
    const target=segment.clone().set(x*c+y*s,row[j+2],x*s-y*c)
    // Fade contradictory estimates before the shortest rotation becomes ambiguous.
    const quality=Math.min(1,target.length()/.45)
    target.normalize()
    const direction=segment.clone().normalize()
    const agreement=Math.min(1,Math.max(0,(1+direction.dot(target))/.32))
    const axis=direction.clone().cross(target)
    if(axis.lengthSq()>1e-12)
      segment.applyAxisAngle(axis.normalize(),direction.angleTo(target)*weight*quality*agreement)
    return segment
  }
  const lower=direct(wrist.clone().sub(elbow),4)
  direct(elbow.sub(shoulder),0).add(shoulder)
  wrist.copy(elbow).add(lower)
}
module.exports={validate,synthetic,applyArm}
