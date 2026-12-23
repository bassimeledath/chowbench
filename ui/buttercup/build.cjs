const fs=require('node:fs'), path=require('node:path'), esbuild=require('esbuild')
const bundle=esbuild.buildSync({
  entryPoints:['player.js'], bundle:true, write:false, platform:'browser',
  minify:true, legalComments:'inline', target:'es2022', nodePaths:require('module').globalPaths
}).outputFiles[0].text
const source=fs.readFileSync('index.html','utf8')
const license=fs.readFileSync(path.resolve(require.resolve('three'),'../../LICENSE'),'utf8')
fs.writeFileSync('Buttercup.html',source.replace('/*BUNDLE*/',()=>bundle.replace(/<\/script/gi,'<\\/script'))+'\n<!--\n'+license+'\n-->')
