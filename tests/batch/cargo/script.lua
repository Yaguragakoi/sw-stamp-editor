-- izu 貨物：コンテナを貨物駅と港に出し、別の貨物駅・港へ運ぶと報酬が出る。
-- コンテナの出し方は公式の Default Cargo Missions と同じ命令を使う。行き先は izu の 9 か所だけ。
STOCK = property.slider("Containers per terminal (%)", 20, 100, 10, 60)
RATE = property.slider("Reward (%)", 25, 400, 25, 100)

RULE = {
	min_dist = 1000,        -- これより近い所どうしは行き先にしない (m)
	main_min = 5000,        -- 「今の行き先」は、できるだけこれより遠い所にする (m)
	per_m = 0.2,            -- 1 m あたりの報酬
	rare = 12000,           -- 珍しい荷物の上乗せの上限（5 km 以上で満額）
	combo_step = 0.05,      -- まとめて届けたときの上乗せ（1 個ごと）
	combo_max = 0.5,
	combo_time = 60 * 60 * 10, -- まとめ便とみなす間隔（10 分）
	fast_bonus = 0.2,       -- 早着の上乗せ
	fast_speed = 20,        -- 早着の目安の速さ (m/s)
	fast_extra = 600,       -- 積み下ろしの分の余裕 (秒)
	leave = 150,            -- 出た所からこれだけ離れたら「出発」(m)
	main_dest = 0.7,        -- その駅の「今の行き先」になる割合
	cap = 160,              -- 同時に出すコンテナの上限
	bonus_every = 20, bonus_money = 50000,
}

TX = {
	en = {
		done = "Container delivered", got = "%s arrived at %s.  $%s", combo = "  x%d in a row +%d%%", fast = "  Fast +20%%", mile = "Freight milestone", mile2 = "%d containers delivered. Bonus $%s",
		tip = "%s\nTo: %s  (%.1f km)\nReward: $%s", away = "\nFast bonus: %d min left", late = "\nOn the way", stop = "\nStop here to deliver",
		map = "Freight: %s\nContainers: %d\nMain destination: %s", list = "%s: %d containers, mostly to %s", stat = "Delivered %d containers, %.0f container-km, $%s in total. %d on the way.",
		help = "?cargo = stock list, ?cargo stats, ?cargo jp / en, ?cargo reset (admin)", nozone = "No freight zones found. Use this addon with the izu map.", reset = "All containers were removed and being placed again.", name = "izu Freight", fail = "Containers could not be created. Type ?cargo debug.", ready = "%d containers at %d terminals. Type ?cargo for the list.",
	},
	jp = {
		done = "コンテナ到着", got = "%s を %s に届けた。 $%s", combo = "  まとめ便 %d 個目 +%d%%", fast = "  早着 +20%%", mile = "貨物の実績", mile2 = "%d 個を届けた。記念ボーナス $%s",
		tip = "%s\n行き先：%s（%.1f km）\n報酬：$%s", away = "\n早着まで残り %d 分", late = "\n輸送中", stop = "\nここで止まると到着",
		map = "貨物：%s\nコンテナ：%d 個\n今の行き先：%s", list = "%s：%d 個、おもに %s 行き", stat = "届けた数 %d 個、のべ %.0f 個km、報酬の合計 $%s。輸送中 %d 個。",
		help = "?cargo＝在庫の一覧、?cargo stats、?cargo jp / en、?cargo reset（管理者）", nozone = "貨物駅が見つかりません。izu マップで使ってください。", reset = "コンテナを全部片づけて、出し直しています。", name = "izu 貨物", fail = "コンテナを作れませんでした。?cargo debug と打ってください。", ready = "コンテナ %d 個、駅と港 %d か所。?cargo で一覧。",
	},
}
NAME = {
	sumi = {"Sumidagawa Freight Terminal", "隅田川貨物ターミナル", "rail"}, suit = {"Suita Freight Terminal", "吹田貨物ターミナル", "rail"},
	yoky = {"Yokohama Port Freight", "横浜港貨物駅", "rail"}, ngyy = {"Nagoya Port Freight", "名古屋港貨物駅", "rail"},
	nhyoko = {"Port of Yokohama", "横浜港", "port"}, nhngy = {"Port of Nagoya", "名古屋港", "port"}, nhshmz = {"Port of Shimizu", "清水港", "port"},
	nhkobe = {"Port of Kobe", "神戸港", "port"}, nhosaka = {"Port of Osaka", "大阪港", "port"},
}

g_savedata = { version = 1, stock = STOCK or 60, rate = RATE or 100, lang = "en", packages = {}, terms = {}, stats = { count = 0, km = 0, money = 0 } }

terms = {}      -- [駅の印] = { spawns = {matrix}, zone = {t,x,y,z}, x, z }
order = {}      -- 駅の印の並び
types = {}      -- コンテナの種類
loaded = {}
addon = nil
timer = 0
turn = 0
filling = false -- 最初の配置の途中か
diag = {}       -- どこで失敗したかの記録（保存データに残す）
seen = {}       -- 前の秒の位置（止まっているかを見る）

function T(k) return (TX[g_savedata.lang] or TX.en)[k] end
function nameOf(k) local n = NAME[k]; if n == nil then return k end; if g_savedata.lang == "jp" then return n[2] end; return n[1] end
function money(v)
	local s = tostring(math.floor(v)); local o = ""
	while #s > 3 do o = "," .. string.sub(s, -3) .. o; s = string.sub(s, 1, #s - 3) end
	return s .. o
end
function count(t) local n = 0; for _ in pairs(t) do n = n + 1 end; return n end
function tagValue(tags, key)
	for _, t in pairs(tags or {}) do
		if string.sub(t, 1, #key + 1) == key .. "=" then return string.sub(t, #key + 2) end
	end
	return nil
end
function dist(a, b) local dx, dz = terms[a].x - terms[b].x, terms[a].z - terms[b].z; return math.sqrt(dx * dx + dz * dz) end

function onCreate(is_world_create)
	local s = g_savedata
	s.packages = s.packages or {}; s.terms = s.terms or {}; s.stats = s.stats or { count = 0, km = 0, money = 0 }
	s.stock = s.stock or 60; s.rate = s.rate or 100; s.lang = s.lang or "en"
	for key, p in pairs(s.packages) do if p.id == nil or p.id <= 0 then s.packages[key] = nil end end   -- 前の版の、実物の無い記録
	addon = server.getAddonIndex()
	diag = { tries = 0, spawned = 0, not_clear = 0, spawn_fail = 0, forced = 0, ticks = 0, lost = 0 }; s.diag = diag
	readTypes()
	readZones()
	diag.terminals = #order   -- 起動の途中には何も出さない。始まってから onTick で少しずつ出す
	filling = true
	drawMap(-1)
end

BOX = { {"SPAM", 1}, {"HOPE", 0.5}, {"ACRES", 0.9}, {"OOPS", 1}, {"LOCKI", 0.25}, {"MCRO", 0.1}, {"SCRAP", 0.1}, {"CLAMOIL", 0.7}, {"NEVER", 0.5}, {"OIL", 0.5}, {"DIESEL", 0.7}, {"JET", 0.6}, {"UNO", 0.5}, {"BANDAO", 1}, {"LANDO", 0.1}, {"DLINE", 0.3}, {"LEE", 0.2}, {"OLIVER", 0.1}, {"GALATOM", 0.2}, {"BELLZOIL", 0.4}, {"HOOK", 0.8} }

function addType(l, c, p)
	local o = server.getLocationComponentData(addon, l, c)
	if o == nil or o.transform == nil then return false end
	table.insert(types, { l = l, c = c, p = p, t = o.transform, id = o.id })
	return true
end

function readTypes()
	types = {}
	local data = server.getAddonData(addon)
	diag.addon = addon; diag.locations = data ~= nil and data.location_count or -1
	-- 名前で探す（コンテナの場所の名前は build.py が書き込む）
	for _, b in ipairs(BOX) do
		local l = server.getLocationIndex(addon, b[1])
		if l ~= nil and l >= 0 then addType(l, 0, b[2]) end
	end
	diag.by_name = #types
	if #types == 0 and data ~= nil then   -- だめなら札で探す
		for l = 0, data.location_count - 1 do
			local loc = server.getLocationData(addon, l)
			if loc ~= nil then
				for c = 0, loc.component_count - 1 do
					local o = server.getLocationComponentData(addon, l, c)
					if o ~= nil and o.type == "vehicle" then addType(l, c, tonumber(tagValue(o.tags, "izu_package") or "") or 0.5) end
				end
			end
		end
	end
	diag.types = #types
end

function readZones()
	terms = {}; order = {}
	for _, z in pairs(server.getZones() or {}) do
		local kind, k = tagValue(z.tags, "izu_cargo"), tagValue(z.tags, "term")
		if kind ~= nil and k ~= nil then
			local t = terms[k]
			if t == nil then t = { spawns = {} }; terms[k] = t; table.insert(order, k) end
			if kind == "spawn" then
				table.insert(t.spawns, z.transform)
			elseif kind == "area" then
				local x, _, zz = matrix.position(z.transform)
				t.zone = { t = z.transform, x = z.size.x, y = z.size.y, z = z.size.z }; t.x = x; t.z = zz
			end
		end
	end
	table.sort(order)
	for i = #order, 1, -1 do
		if terms[order[i]].zone == nil or #terms[order[i]].spawns == 0 then terms[order[i]] = nil; table.remove(order, i) end
	end
	for _, k in ipairs(order) do
		local s = g_savedata.terms[k]
		if s == nil then s = {}; g_savedata.terms[k] = s end
		s.ui = server.getMapID(); s.label = nil
		if s.main == nil or terms[s.main] == nil then s.main = pickDest(k, true) end
	end
end

-- 行き先を選ぶ。same＝同じ種類（貨物駅どうし・港どうし）を先に選ぶ
function pickDest(k, same)
	local a, b = {}, {}
	for _, o in ipairs(order) do
		if o ~= k and dist(k, o) >= RULE.min_dist then
			table.insert(b, o)
			if NAME[o] ~= nil and NAME[k] ~= nil and NAME[o][3] == NAME[k][3] and dist(k, o) >= RULE.main_min then table.insert(a, o) end
		end
	end
	if same and #a > 0 then b = a end
	if #b == 0 then return nil end
	return b[math.random(1, #b)]
end

function stockOf(k)
	local n = 0
	for _, p in pairs(g_savedata.packages) do if p.from == k and not p.left then n = n + 1 end end
	return n
end

function target(k) return math.max(1, math.floor(#terms[k].spawns * g_savedata.stock / 100 + 0.5)) end

-- 最初の配置：1 回に 1 個ずつ。全部そろったら終わり
function fillStep()
	for _, k in ipairs(order) do
		if stockOf(k) < target(k) then refill(k, true); return end
	end
	filling = false
	greet()
end

function refill(k, first)   -- first＝最初の配置。空きの確認をしない
	local t, s = terms[k], g_savedata.terms[k]
	if count(g_savedata.packages) >= RULE.cap or #types == 0 or diag.spawn_fail >= 5 then return end
	local have = stockOf(k)
	if have >= target(k) then s.full = true; return end
	if s.full and have <= 1 then s.full = false; s.main = pickDest(k, true) end   -- 出しきったら次の行き先へ
	diag.tries = diag.tries + 1
	local used = {}
	for _, p in pairs(g_savedata.packages) do if p.from == k and not p.left then used[p.slot] = true end end
	local free, blocked = {}, {}
	for i, m in ipairs(t.spawns) do
		if not used[i] then
			if first or server.isLocationClear(m, 3, 3, 5) then table.insert(free, i) else table.insert(blocked, i); diag.not_clear = diag.not_clear + 1 end
		end
	end
	if #free == 0 then
		-- 1 個も出ていないのに全部「空いていない」なら、確認のほうを信じない
		if have > 0 or #blocked == 0 then return end
		free = blocked; diag.forced = diag.forced + 1
	end
	local slot = free[math.random(1, #free)]
	local to = s.main
	if to == nil or math.random() > RULE.main_dest then to = pickDest(k, false) end
	if to == nil then return end
	local sum = 0
	for _, c in ipairs(types) do sum = sum + c.p end
	local r, ty = math.random() * sum, types[#types]
	for _, c in ipairs(types) do r = r - c.p; if r <= 0 then ty = c; break end end
	local m = matrix.multiply(t.spawns[slot], ty.t)
	local o = server.spawnAddonComponent(m, addon, ty.l, ty.c, -1)
	local id = nil
	if o ~= nil then id = (o.vehicle_ids ~= nil and o.vehicle_ids[1]) or nil end
	if id == nil or id <= 0 then   -- 0 は「作れなかった」
		diag.spawn_fail = diag.spawn_fail + 1
		if diag.spawn_fail == 5 then filling = false; server.announce(T("name"), T("fail"), -1) end
		return
	end
	diag.spawned = diag.spawned + 1
	if o == nil then o = {} end
	local d = dist(k, to)
	local pay = (d * RULE.per_m * (math.random(90, 110) / 100) + (1 - ty.p) * RULE.rare * math.min(1, d / 5000)) * g_savedata.rate / 100
	local x, _, z = matrix.position(m)
	id = math.floor(id)
	g_savedata.packages[tostring(id)] = { id = id, from = k, to = to, slot = slot, name = o.display_name or "Container", pay = math.max(100, math.ceil(pay / 100) * 100), d = d, x = x, z = z, left = false, time = 0, life = 60 * 60 * math.random(60, 120) }
	loaded[id] = nil
end

function deliver(key, p)
	local st, term = g_savedata.stats, g_savedata.terms[p.to]
	if term.combo_t ~= nil and term.combo_t > 0 then term.combo = (term.combo or 0) + 1 else term.combo = 1 end
	term.combo_t = RULE.combo_time
	local cb = math.min(RULE.combo_max, (term.combo - 1) * RULE.combo_step)
	local fast = p.time / 60 <= p.d / RULE.fast_speed + RULE.fast_extra
	local pay = math.floor(p.pay * (1 + cb + (fast and RULE.fast_bonus or 0)) + 0.5)
	local msg = string.format(T("got"), p.name, nameOf(p.to), money(pay))
	if cb > 0 then msg = msg .. string.format(T("combo"), term.combo, math.floor(cb * 100 + 0.5)) end
	if fast then msg = msg .. string.format(T("fast")) end
	server.notify(-1, T("done"), msg, 4)
	st.count = st.count + 1; st.km = st.km + p.d / 1000; st.money = st.money + pay
	local extra = 0
	if st.count % RULE.bonus_every == 0 then
		extra = math.floor(RULE.bonus_money * g_savedata.rate / 100); st.money = st.money + extra
		server.notify(-1, T("mile"), string.format(T("mile2"), st.count, money(extra)), 4)
	end
	server.setCurrency(server.getCurrency() + pay + extra, server.getResearchPoints() + 1)
	remove(key, p)
end

function remove(key, p)
	g_savedata.packages[key] = nil; seen[key] = nil; loaded[p.id] = nil
	server.despawnVehicle(p.id, true)
end

-- 1 秒に 1 回、コンテナ 1 個を見る
function check(key, p)
	if terms[p.to] == nil or terms[p.from] == nil then remove(key, p); return end
	local m, ok = server.getVehiclePos(p.id)
	if not ok then
		p.miss = (p.miss or 0) + 1; diag.no_pos = (diag.no_pos or 0) + 1
		return
	end
	p.miss = nil
	local x, y, z = matrix.position(m)
	local far = math.sqrt((x - p.x) ^ 2 + (z - p.z) ^ 2)
	if not p.left and far > RULE.leave then p.left = true; p.time = 0 end
	local q = terms[p.to].zone
	local inside = p.left and server.isInTransformArea(m, q.t, q.x, q.y, q.z)
	if inside then
		local s = seen[key]
		if s ~= nil and (x - s[1]) ^ 2 + (y - s[2]) ^ 2 + (z - s[3]) ^ 2 < 0.25 then
			s[4] = s[4] + 1
			if s[4] >= 3 then deliver(key, p); return end   -- 3 秒止まったら到着
		else
			seen[key] = { x, y, z, 0 }
		end
	else
		seen[key] = nil
	end
	-- 出発しないまま時間がたった物は、近くに人がいないときだけ入れ替える
	if not loaded[p.id] and ((not p.left and p.time > p.life) or (p.left and p.time > 60 * 60 * 360)) then remove(key, p); return end
	if loaded[p.id] then
		local tip = string.format(T("tip"), p.name, nameOf(p.to), p.d / 1000, money(p.pay))
		if inside then tip = tip .. T("stop")
		elseif p.left then
			local rest = p.d / RULE.fast_speed + RULE.fast_extra - p.time / 60
			if rest > 0 then tip = tip .. string.format(T("away"), math.ceil(rest / 60)) else tip = tip .. T("late") end
		end
		server.setVehicleTooltip(p.id, tip)
	end
end

function onTick(game_ticks)
	local dt = game_ticks or 1
	timer = timer + 1
	diag.ticks = diag.ticks + 1
	if timer >= 60 then timer = 0 end
	local todo = {}
	for key, p in pairs(g_savedata.packages) do
		p.time = p.time + dt
		if p.id % 60 == timer then table.insert(todo, key) end
	end
	for _, key in ipairs(todo) do local p = g_savedata.packages[key]; if p ~= nil then check(key, p) end end
	for _, s in pairs(g_savedata.terms) do if s.combo_t ~= nil and s.combo_t > 0 then s.combo_t = s.combo_t - dt end end
	if filling then
		if diag.ticks > 180 and timer % 10 == 5 then if #order > 0 then fillStep() else filling = false; greet() end end
	elseif timer % 20 == 10 and #order > 0 then   -- 補充は 1 秒に 3 か所、1 個ずつ
		turn = turn % #order + 1
		refill(order[turn])
	end
	if timer == 0 then
		map_t = (map_t or 0) + 1
		if map_t >= 15 then map_t = 0; drawMap(-1) end
	end
end

function greet()
	server.announce(T("name"), string.format(T("ready"), count(g_savedata.packages), #order), -1)
end

function drawMap(peer)
	for _, k in ipairs(order) do
		local s = g_savedata.terms[k]
		local label = string.format(T("map"), nameOf(k), stockOf(k), s.main and nameOf(s.main) or "-")
		if peer ~= -1 or s.label ~= label then
			server.removeMapID(peer, s.ui)
			server.addMapLabel(peer, s.ui, 3, label, terms[k].x, terms[k].z)
			if peer == -1 then s.label = label end
		end
	end
end

function onPlayerJoin(steam_id, name, peer_id, is_admin, is_auth) drawMap(peer_id) end
function onVehicleLoad(id) loaded[id] = true end
function onVehicleUnload(id) loaded[id] = nil end
function onVehicleDespawn(id, peer_id)
	local key = tostring(math.floor(id)); loaded[id] = nil
	if g_savedata.packages[key] ~= nil then g_savedata.packages[key] = nil; seen[key] = nil; diag.lost = diag.lost + 1 end
end

function onCustomCommand(full_message, peer_id, is_admin, is_auth, command, one)
	if command ~= "?cargo" then return end
	local say = function(m) server.announce(T("name"), m, peer_id) end
	if one == "jp" or one == "en" then
		g_savedata.lang = one; drawMap(-1); say(T("help"))
	elseif one == "stats" then
		local n = 0
		for _, p in pairs(g_savedata.packages) do if p.left then n = n + 1 end end
		say(string.format(T("stat"), g_savedata.stats.count, g_savedata.stats.km, money(g_savedata.stats.money), n))
	elseif one == "debug" then
		local t = {}
		for k, v in pairs(diag) do table.insert(t, k .. "=" .. tostring(v)) end
		table.sort(t); say(table.concat(t, "  ") .. "  now=" .. count(g_savedata.packages))
	elseif one == "reset" and is_admin then
		local keys = {}
		for key in pairs(g_savedata.packages) do table.insert(keys, key) end
		for _, key in ipairs(keys) do remove(key, g_savedata.packages[key]) end
		readTypes(); readZones(); filling = true; diag.spawn_fail = 0; drawMap(-1); say(T("reset"))
	else
		if #order == 0 then say(T("nozone")); return end
		for _, k in ipairs(order) do local s = g_savedata.terms[k]; say(string.format(T("list"), nameOf(k), stockOf(k), s.main and nameOf(s.main) or "-")) end
		say(T("help"))
	end
end
