fn step(a: &[i32], out: &mut [i32]) {
    for y in 0..64 {
        let b = y*64;
        let u = (b+4032)&4095;
        let d = (b+64)&4095;
        for x in 0..64 {
            let l = (x+63)&63;
            let r = (x+1)&63;
            let n = a[u+l]+a[u+x]+a[u+r]+a[b+l]+a[b+r]+a[d+l]+a[d+x]+a[d+r];
            out[b+x] = (n == 3 || (n == 2 && a[b+x] != 0)) as i32;
        }
    }
}

fn main() {
    let mut a = vec![0;4096];
    let mut z = vec![0;4096];
    let mut seed = 17;
    for x in &mut a {
        seed = (seed*1665+1013903)&1048575;
        *x = seed >> 19;
    }
    for _ in 0..100 {
        step(&a, &mut z);
        step(&z, &mut a);
    }
    let s: i32 = a.iter().enumerate().map(|(i,x)| (i as i32+1)*x).sum();
    println!("{s}");
}
