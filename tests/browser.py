# 使い方：python3 tests/browser.py <html> <rom の親フォルダ> <出力 png の頭>
import sys,asyncio,json
from playwright.async_api import async_playwright
html,rom,out=sys.argv[1:4]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg=await b.new_page(viewport={'width':1500,'height':900}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None); pg.on('dialog',lambda d:asyncio.ensure_future(d.accept()))
        await pg.goto('file://'+html); await pg.wait_for_timeout(800)
        await pg.set_input_files('#dirInput',rom); await pg.wait_for_timeout(1500)
        r=await pg.evaluate('''async()=>{const E=window.__swEditor,o={};const t0=performance.now();await E.loadTile('data/tiles/arid_island_20_8.xml');o.tile=E.state.tile&&E.state.tile.name;
          const run=async(mode,pts,auto)=>{E.setMode(mode);if(mode==='rail'&&E.setRailDraw)E.setRailDraw(true);await E.ensureTerrainSoup();const a=document.getElementById(mode==='rail'?'railAutoBr':'rAutoBr');if(a){a.checked=!!auto;}E.state.roadPoints.length=0;for(const [x,z,ty] of pts){const y=E.state.terrain.idx.height(x,z,0)+(ty==='elevated'?10:1);E.addRoadPoint({x,y,z},ty||'ground');}
            E.updateRoadPreview();const pre=document.getElementById(mode==='rail'?'railPtInfo':'roadInfo').textContent;const n0=E.state.terrain.soup.pos.length/9;await E.generateRoad(true);return {pre,n0,n1:E.state.terrain.soup.pos.length/9,st:document.getElementById('status').textContent.slice(0,160)};};
          o.road=await run('road',[[-440,-200],[0,-120,'elevated'],[440,-60]]);
          o.auto=await run('road',[[-440,100],[-150,160],[150,220],[440,150]],true);if(E.setRailDraw)o.rail=await run('rail',[[-440,330],[-150,300],[150,340],[440,330]],true);o.hasRail=!!E.setRailDraw;const nu=E.state.terrain.soup.pos.length/9;await E.undoRoad();o.undo=[nu,E.state.terrain.soup.pos.length/9];E.setMode('road');o.ms=Math.round(performance.now()-t0);return o;}''')
        print(json.dumps(r,ensure_ascii=False,indent=1)); await pg.wait_for_timeout(800); await pg.screenshot(path=out+'.png'); print('errors',errs[:6]); await b.close()
asyncio.run(main())
