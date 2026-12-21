use std::thread;

extern "C" {
    fn rt_begin();
    fn rt_ready();
    fn rt_end();
    fn rt_sqrt(x:f64) -> f64;
    fn rt_put(index:i32, value:i32);
}

#[derive(Copy, Clone)]
struct Node {
    x0:f64,y0:f64,z0:f64,x1:f64,y1:f64,z1:f64,x:f64,y:f64,z:f64,
}
fn smaller(a:f64,b:f64) -> f64 { if a<b { a } else { b } }
fn larger(a:f64,b:f64) -> f64 { if a>b { a } else { b } }
fn leaf(x:f64,y:f64,z:f64) -> Node {
    Node{x0:x-0.625,y0:y-0.625,z0:z-0.625,x1:x+0.625,y1:y+0.625,z1:z+0.625,x,y,z}
}
fn pair(a:Node,b:Node) -> Node {
    Node{x0:smaller(a.x0,b.x0),y0:smaller(a.y0,b.y0),z0:smaller(a.z0,b.z0),
         x1:larger(a.x1,b.x1),y1:larger(a.y1,b.y1),z1:larger(a.z1,b.z1),x:0.,y:0.,z:0.}
}
fn scene() -> [Node;15] {
    let a=leaf(-2.25,-0.75,4.5);
    let b=leaf(-2.25,0.75,4.);
    let c=leaf(-0.75,-0.75,3.75);
    let d=leaf(-0.75,0.75,4.25);
    let e=leaf(0.75,-0.75,4.25);
    let f=leaf(0.75,0.75,3.75);
    let g=leaf(2.25,-0.75,4.);
    let h=leaf(2.25,0.75,4.5);
    let (p,q,r,s)=(pair(a,b),pair(c,d),pair(e,f),pair(g,h));
    let (left,right)=(pair(p,q),pair(r,s));
    [pair(left,right),left,right,p,q,r,s,a,b,c,d,e,f,g,h]
}
fn nearest(nodes:&[Node;15],k:usize,dx:f64,dy:f64,limit:f64) -> f64 {
    let n=nodes[k];
    let (ax,bx,ay,by)=(n.x0/dx,n.x1/dx,n.y0/dy,n.y1/dy);
    let enter=larger(n.z0,larger(smaller(ax,bx),smaller(ay,by)));
    let leave=smaller(n.z1,smaller(larger(ax,bx),larger(ay,by)));
    if enter>leave || enter>limit { return limit }
    if k<7 {
        let hit=nearest(nodes,k*2+1,dx,dy,limit);
        return nearest(nodes,k*2+2,dx,dy,hit)
    }
    let a=dx*dx+dy*dy+1.;
    let b=n.x*dx+n.y*dy+n.z;
    let c=n.x*n.x+n.y*n.y+n.z*n.z-0.390625;
    let disc=b*b-a*c;
    if disc<0. { return limit }
    smaller(limit,(b-unsafe{rt_sqrt(disc)})/a)
}
fn advance(mut x:u32) -> u32 { x^=x<<13; x^=x>>17; x^(x<<5) }
fn render(nodes:&[Node;15],start:i32,stop:i32) {
    for y in start..stop {
        for x in 0..160 {
            let index=y*160+x;
            let mut state=(index+271829) as u32;
            let mut shade=0.;
            for _ in 0..4 {
                state=advance(state);
                let u=((state&65535) as f64+0.5)/65536.;
                state=advance(state);
                let v=((state&65535) as f64+0.5)/65536.;
                let dx=(x as f64+u-80.)*0.0105;
                let dy=(50.-y as f64-v)*0.0105;
                let t=nearest(nodes,0,dx,dy,16.);
                shade+=if t<16. { 250.-(t-3.)*95. } else { 20.+12.*dy };
            }
            // Each worker writes only to its disjoint stripe.
            unsafe {rt_put(index,(shade*0.25) as i32)}
        }
    }
}
fn main() {
    let workers:i32=std::env::args().nth(1).unwrap().parse().unwrap();
    assert!(matches!(workers,0|1|2|4|8));
    unsafe {rt_begin()}
    let nodes=scene();
    unsafe {rt_ready()}
    if workers==0 { render(&nodes,0,100) }
    else {
        let nodes=&nodes;
        thread::scope(|scope| {
            for i in 0..workers {
                scope.spawn(move || render(nodes,100*i/workers,100*(i+1)/workers));
            }
        });
    }
    unsafe {rt_end()}
}
