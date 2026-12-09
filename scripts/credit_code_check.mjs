import process from "node:process";
const C = "0123456789ABCDEFGHJKLMNPQRTUWXY";
const W = [1,3,9,27,19,26,16,17,20,29,25,13,8,24,10,30,28];
for (const raw of process.argv.slice(2)) {
  const code = raw.trim().toUpperCase();
  const total = [...code.slice(0,17)].reduce((sum, ch, i) => sum + C.indexOf(ch) * W[i], 0);
  const idx = (31 - (total % 31)) % 31;
  console.log(`${code} total=${total} rem=${total % 31} expected=${C[idx]} actual=${code[17]} valid=${C[idx] === code[17]}`);
}
