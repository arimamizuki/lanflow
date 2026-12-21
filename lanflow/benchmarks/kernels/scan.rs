fn main() {
    let mut rows = Vec::<[i32;16]>::with_capacity(100000);
    for i in 0..100000 {
        let mut row = [0;16];
        for j in 0..14 {
            row[j] = i%16 + j as i32;
        }
        row[14] = i%16;
        row[15] = i%8;
        rows.push(row);
    }
    let mut total = 0;
    for r in 0..128 {
        let mask = r&15;
        for row in &rows {
            total += (row[14]^mask)+row[15];
        }
    }
    println!("{total}");
}
