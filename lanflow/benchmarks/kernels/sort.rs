fn sort(a: &mut [i32], l: i32, h: i32) {
    if l >= h { return; }
    let mut i = l;
    let mut j = h;
    let p = a[((l+h)/2) as usize];
    while i <= j {
        while a[i as usize] < p { i += 1; }
        while a[j as usize] > p { j -= 1; }
        if i <= j {
            a.swap(i as usize, j as usize);
            i += 1;
            j -= 1;
        }
    }
    sort(a,l,j);
    sort(a,i,h);
}

fn main() {
    let mut a = vec![0;200000];
    let mut x = 17;
    for elt in &mut a {
        x = (x*1665+1013903)&1048575;
        *elt = x;
    }
    sort(&mut a,0,199999);
    let mut s = 0;
    for (i,x) in a.iter().enumerate() {
        s = (s+x*(1+(i as i32&255)))&1073741823;
    }
    println!("{s}");
}
