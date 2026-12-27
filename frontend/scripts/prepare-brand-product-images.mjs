import { mkdir, stat } from "node:fs/promises";
import path from "node:path";
import sharp from "sharp";

const sourceDir = path.join(process.cwd(), "public/brands/products/official");
const outputDir = path.join(process.cwd(), "public/brands/products/clean");

const files = [
  "yaskawa-l1000a.jpg",
  "monarch-nice3000.png",
  "hpmont-mont72.png",
  "zilabeg-zadyn4c.jpg",
  "delta-vfd-el.jpg",
  "inovance-md310.webp",
  "growatt-spf-5000-es.png",
  "siemens-v20.png",
  "fuji-frenic-lift-lm1.webp",
  "danfoss-fc51.jpg",
  "abb-acs880.jpg",
  "invt-gd300l.jpg",
  "sbt-l450n.jpg",
  "teta-ma610.jpg",
  "voltronic-axpert-vm-ii.jpg",
  "sma-sunny-boy-5.png",
  "fronius-primo.webp",
  "huawei-sun2000-m1.png",
  "sungrow-sg-rt.png",
  "goodwe-sdt-g3.png",
  "solis-s6-pro.png",
  "sofar-hyd-lt1.png",
  "must-pv1800-pro-ii.jpg",
  "saba-smart-plus-b.jpg",
  "iran-trans-it200d.jpg",
  "tosan-1420ix.webp",
  "jasic-evo200p.png",
  "arva-2112.jpg",
  "schneider-atv320.jpg",
];

await mkdir(outputDir, { recursive: true });

for (const file of files) {
  const output = path.join(outputDir, `${file.slice(0, file.lastIndexOf("."))}.webp`);
  await sharp(path.join(sourceDir, file))
    .rotate()
    .trim({ background: { r: 255, g: 255, b: 255 }, threshold: 12 })
    .resize({ width: 900, height: 760, fit: "inside", withoutEnlargement: true })
    .webp({ quality: 88, effort: 5 })
    .toFile(output);
  const result = await stat(output);
  console.log(`${path.basename(output)} ${result.size} bytes`);
}
