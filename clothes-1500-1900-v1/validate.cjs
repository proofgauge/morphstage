const fs = require('fs');
const validator = require('gltf-validator');
(async () => {
  const list = fs.readdirSync('scenes').filter(x=>x.endsWith('.glb'));
  if (list.length !== 35) throw new Error('missing files');
  for (const name of list) {
    const data = new Uint8Array(fs.readFileSync('scenes/' + name));
    const {issues} = await validator.validateBytes(data, {maxIssues:1000});
    console.log(name, issues.numErrors, issues.numWarnings, issues.numInfos);
    if (issues.numErrors || issues.numWarnings) {
      console.error(issues.messages.slice(0,3));
      process.exitCode = 1;
    }
  }
})().catch(e=>{console.error(e);process.exitCode=1});
