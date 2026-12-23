const fs=require('fs'),crypto=require('crypto'),M=require('./malha.cjs')();
const src=__dirname+'/../L2-24-leitor-datasheet/receipt-l2-24.json';const bytes=fs.readFileSync(src),r=JSON.parse(bytes);
const tetra=M.example(),q=M.inspect(tetra),hole=M.inspect(tetra.slice(1));
const dims=r.facts[0].value_mm;const scaleUnknown=true;
const checks={closed_tetra:q.closedTopology===true,volume_unitless:Math.abs(q.components[0].signedVolume-1/6)<1e-9,missing_face_detected:hole.boundaryEdges===3&&hole.closedTopology===false,supplied_unit:r.facts[0].ocr_supplied&&dims===100};
const rec={checks,pass_fixture:Object.values(checks).every(Boolean),closed:q.closedTopology,unitless_volume:q.components[0].signedVolume,open_edges:hole.boundaryEdges,datasheet_value_mm:dims,scale_unknown:scaleUnknown,source_sha:crypto.createHash('sha256').update(fs.readFileSync(__dirname+'/malha.cjs')).digest('hex'),scope:'S3D pure unitless synthetic tetrahedron mesh topology, separate L2-24 supplied artificial OCR unit; no relationship inferred, ROBOFICINA visual project untouched, no hardware/material/manufacturing/print/control; actual VOLTA integration blocked'};
fs.writeFileSync(__dirname+'/receipt-l3-12.json',JSON.stringify(rec,null,2));console.log(JSON.stringify(rec));
