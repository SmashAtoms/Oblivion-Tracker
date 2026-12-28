type Point=number[]
const distance=(a:Point,b:Point)=>Math.hypot(a[0]-b[0],a[1]-b[1],(a[2]-b[2])*1.5)
// Walk only recorded navigation links. Short endpoint connectors are drawn separately.
export function interiorPath(nodes:Point[],edges:number[][],start:Point,end:Point):Point[]{
  if(!nodes.length)return []
  const closest=(p:Point)=>nodes.reduce((best,n,i)=>distance(n,p)<distance(nodes[best],p)?i:best,0)
  const a=closest(start),b=closest(end)
  const links=nodes.map(()=>[] as number[])
  for(const [i,j] of edges){links[i].push(j);links[j].push(i)}
  const cost=nodes.map(()=>Infinity),prev=nodes.map(()=>-1),queue=new Set([a])
  cost[a]=0
  while(queue.size){
    let i=-1
    for(const v of queue)if(i<0||cost[v]<cost[i])i=v
    if(i===b)break
    queue.delete(i)
    for(const j of links[i]){
      const next=cost[i]+distance(nodes[i],nodes[j])
      if(next<cost[j]){cost[j]=next;prev[j]=i;queue.add(j)}
    }
  }
  if(!Number.isFinite(cost[b]))return []
  const path:Point[]=[]
  for(let i=b;i>=0;i=prev[i])path.unshift(nodes[i])
  return path
}

// Raw REFR positions are XYZ. Navigation nodes and live routing use YXZ.
export function roomPoint([x,y,z]:Point):Point {return [y,x,z]}
