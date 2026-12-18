# Pixelorama MCP eval_gdscript. Run in an empty build tab. params.art ends in /docs/art/pixel/.
func merged(b: Image, h: Image):
	var out = b.duplicate()
	out.blit_rect_mask(h, h, Rect2i(0,0,128,128), Vector2i.ZERO)
	return out

func build_cels(art, kind, d, count, rules, inks):
	var z = ZIPReader.new()
	var path = art+"snow-white-"+kind+"-96-v1/snow-white-"+kind+"-96-"+d+"-v1.pxo"
	if z.open(path) != OK: return "Cannot open "+path
	var meta = JSON.parse_string(z.read_file("data.json").get_string_from_utf8())
	var frames = []
	var checks = []
	for f in range(count):
		var key = "%s-%s-%d" % [kind,d,f+1]
		var pics = []
		for i in range(3):
			var pixels = z.read_file("image_data/frames/%d/layer_%d" % [f+1,i+1])
			if pixels.size()!=65536: return "Source "+key
			pics.append(Image.create_from_data(128,128,false,Image.FORMAT_RGBA8,pixels))
		var b = pics[1]
		var h = pics[2]
		var original = merged(b,h)
		var points = rules.moves.get(key,[])
		for pt in points:
			var pos = Vector2i(int(pt[0]),int(pt[1]))
			if b.get_pixelv(pos).a != 1.0 or h.get_pixelv(pos).a != 0.0: return "Move "+key
			h.set_pixelv(pos,b.get_pixelv(pos))
			b.set_pixelv(pos,Color.TRANSPARENT)
		if merged(b,h).get_data()!=original.get_data(): return "Move RGBA mismatch "+key
		var edits = rules.neutral.get(key,[]).duplicate(true)
		if rules.placements.has(key):
			var origin = rules.placements[key]
			for j in range(3):
				var line = rules.badge[j]
				if d=="ne": line=line.reverse()
				edits.append([origin[0],origin[1]+j,line])
		if kind=="idle":
			for part in ["plates","gloves","armor","wrap","boots"]:
				edits.append_array(rules.details[d][part])
		var touched = {}
		for patch in edits:
			var y = int(patch[1])
			for j in range(patch[2].length()):
				var symbol = patch[2][j]
				if symbol==".": continue
				var p = Vector2i(int(patch[0])+j,y)
				if original.get_pixelv(p).a!=1.0 or touched.has(p): return "Invalid patch "+key+str(p)
				var top = b
				if h.get_pixelv(p).a==1.0:
					if key!="idle-se-1" or not Rect2i(50,78,4,5).has_point(p): return "Head "+key+str(p)
					top=h
				var ink = inks[symbol]
				if top.get_pixelv(p)!=ink: touched[p]=true
				top.set_pixelv(p,ink)
		# Idle review pass. Every row records both the approved start color and its replacement.
		if kind=="idle":
			for group in rules.idle_cleanup[d].values():
				for row in group:
					if row[2].length()!=row[3].length(): return "Bad idle run"
					for off in range(row[2].length()):
						var pos2=Vector2i(int(row[0])+off,int(row[1]))
						var target=b
						if h.get_pixelv(pos2).a==1.0:
							if d!="se" or not Rect2i(50,78,5,5).has_point(pos2): return "Head "+str(pos2)
							target=h
						if target.get_pixelv(pos2).to_rgba32()!=inks[row[2][off]].to_rgba32():
							return "Unexpected idle color "+d+str(pos2)
						target.set_pixelv(pos2,inks[row[3][off]])
						touched[pos2]=true
		# SE1 only. The source render cropped the hair-occluded part of the near arm.
		# Fill exclusively transparent cells in the body. Do not cover the hair or the badge.
		for row in rules.arm_fill.get(key,[]):
			for j in range(row[2].length()):
				var point = Vector2i(int(row[0])+j,int(row[1]))
				if key!="walk-se-1" or not Rect2i(48,79,7,16).has_point(point): return "Arm bounds"
				if b.get_pixelv(point).a!=0.0 or h.get_pixelv(point).a!=0.0: return "Occupied arm point"
				b.set_pixelv(point,inks[row[2][j]])
				touched[point]=true
		# Motion pass, applied to visible body pixels after all preserved V2 fixes.
		var detail = {}
		for runs in rules.motion_detail[key].values():
			for row in runs:
				if row[2].length()!=row[3].length(): return "Motion row length "+key
				for dx in range(row[2].length()):
					var p3=Vector2i(int(row[0])+dx,int(row[1]))
					if h.get_pixelv(p3).a!=0 or detail.has(p3) or touched.has(p3):
						return "Protected point "+key+str(p3)
					if b.get_pixelv(p3).to_rgba32()!=inks[row[2][dx]].to_rgba32():
						return "Unexpected motion color "+key+str(p3)
					b.set_pixelv(p3,inks[row[3][dx]])
					detail[p3]=true
		frames.append(pics)
		checks.append(detail.size())
	z.close()
	return {"frames":frames,"layers":meta.layers,"checks":checks}

func run(api,image:Image,project,params:Dictionary):
	if image.get_used_rect().has_area(): return "Use an empty build tab"
	var art = str(params.art)
	var rules = JSON.parse_string(FileAccess.get_file_as_string(art+"snow-white-idle-96-v2/source/recipe.json"))
	var palette = JSON.parse_string(FileAccess.get_file_as_string(art+"snow-white-idle-v1/palette.json"))
	var inks = {}
	for i in range(palette.size()): inks[rules.codes[i]]=Color.from_string(palette[i],Color.TRANSPARENT)
	var jobs = {}
	# The approved idle assets may never be overwritten.
	for kind in ["walk","sit"]:
		for d in ["se","ne"]:
			if params.get("only","") not in ["",kind,kind+"-"+d]: continue
			var data = build_cels(art,kind,d,4 if kind=="walk" else 1,rules,inks)
			if data is String: return data
			jobs[kind+"-"+d]=data
	var raw = api.raw_api
	var saves = raw.import.open_save_autoload()
	var frame_script = load("res://src/Classes/Frame.gd")
	var results = {}
	for id in jobs:
		var kind = id.split("-")[0]
		var d = id.split("-")[1]
		var other = "sw" if d=="se" else "nw"
		var out = art+"snow-white-"+kind+"-96-v2/"
		var parts = out if kind=="idle" else out+"layers/"
		DirAccess.make_dir_recursive_absolute(parts)
		var job = jobs[id]
		var count = job.frames.size()
		var frames = Array([],TYPE_OBJECT,"RefCounted",frame_script)
		var title = "snow-white-"+kind+"-96-"+d+"-v2"
		var work = raw.project.new_project(frames,title,Vector2(128,128),Color.TRANSPARENT)
		raw.project.current_project = work
		while work.frames.size()<count: raw.project.add_new_frame(work.frames.size()-1)
		while work.layers.size()<3: raw.project.add_new_layer(work.layers.size()-1,job.layers[work.layers.size()].name,0)
		for i in range(3):
			work.layers[i].index=i
			work.layers[i].name=job.layers[i].name
		work.order_layers()
		work.fps=6
		work.layers[0].visible=false
		work.layers[0].locked=true
		var strip=Image.create(128*count,128,false,Image.FORMAT_RGBA8)
		var flipped=Image.create(128*count,128,false,Image.FORMAT_RGBA8)
		for f in range(count):
			var suffix = "-"+str(f+1) if kind=="walk" else ""
			var tag = d if kind=="idle" else id+suffix
			for i in range(3):
				var cel = work.frames[f].cels[i]
				var pic = job.frames[f][i]
				cel.get_image().blit_rect(pic,Rect2i(0,0,128,128),Vector2i.ZERO)
				cel.update_texture()
				if i>0:
					pic.save_png(parts+("body-" if i==1 else "head-")+tag+".png")
			var result = merged(job.frames[f][1],job.frames[f][2])
			strip.blit_rect(result,Rect2i(0,0,128,128),Vector2i(f*128,0))
			if count>1: result.save_png(out+id+suffix+".png")
			result.flip_x()
			flipped.blit_rect(result,Rect2i(0,0,128,128),Vector2i(f*128,0))
			if count>1: result.save_png(out+kind+"-"+other+suffix+".png")
		strip.save_png(out+id+".png")
		flipped.save_png(out+kind+"-"+other+".png")
		work.current_frame=0
		work.save_path=out+title+".pxo"
		saves.save_pxo_file(work.save_path,false)
		if not FileAccess.file_exists(work.save_path): return "Save failed "+id
		results[id]=job.checks
	raw.project.current_project=project
	return results
