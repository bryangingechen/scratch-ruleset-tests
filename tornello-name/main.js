const { spawnSync } = require('child_process');
const path = require('path');
process.exit(spawnSync('python3', [path.join(__dirname, 'make.py')], { stdio: 'inherit' }).status ?? 1);
