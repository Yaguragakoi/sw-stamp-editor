# 悪い条件での試験：空き確認がいつも偽／位置が取れない／名前で見つからない／作成直後の数
import test as X
def go(name,patch,ticks=3600):
    L,W=X.run(5);L.execute('g_savedata.packages={}');W['v'].clear();L.execute(patch);g=L.globals();g.onCreate(True);a=len(W['v']);[g.onTick(1) for _ in range(ticks)];g.onCustomCommand('',0,True,True,'?cargo','debug');print(name,'作成直後',a,'その後',len(W['v']),W['say'][-1])
    return a
assert go('ふつう','')==59
assert go('空き確認がいつも偽','server.isLocationClear=function() return false end')==59
assert go('位置が取れない','server.getVehiclePos=function() return nil,false end')==59
assert go('名前で見つからない','server.getLocationIndex=function() return -1,false end')==59
