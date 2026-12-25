import test as X,os
def go(name,patch,ticks=3600):
    L,W=X.run(5);L.execute('g_savedata.packages={}');W['v'].clear();L.execute(patch);g=L.globals();g.onCreate(True);a=len(W['v']);[g.onTick(1) for _ in range(ticks)];g.onCustomCommand('',0,True,True,'?cargo','debug');print(name,'起動中',a,'1分後',len(W['v']),W['say']);assert a==0
    return len(W['v'])
assert go('ふつう','')==59
assert go('空き確認がいつも偽','server.isLocationClear=function() return false end')==59
assert go('位置が取れない','server.getVehiclePos=function() return nil,false end')==59
assert go('名前で見つからない','server.getLocationIndex=function() return -1,false end')==59
assert go('車両が作れない','server.spawnAddonComponent=function() return {vehicle_ids={0}},true end')==0
