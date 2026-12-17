# Pixelorama 1.2.3 / PixMcpBridge. Run with a fresh 128×128 canvas.
# The 96px sprite is read ONLY in guide(). All visible body contours use 128px controls.
const SIZE = 128
const RECT = Rect2i(0, 0, SIZE, SIZE)
const DIRS = [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]
const INK = Color("#27052d")
const LINE = Color("#593950")
const LIGHT = Color("#fde4c7")
const SKIN = Color("#fcd8b7")
const TAN = Color("#fcc09a")
const SHADE = Color("#f4ae88")
const CLOTH = Color("#bfbbc5")
const MID = Color("#938a9a")
const DARK = Color("#695b74")
const RED = Color("#ee3c51")
const BLUE = Color("#2479ec")
const TRIM = Color("#fff0d5")
const SKIRT = Color("#574865")
const LILAC = Color("#d5c6e5")
const HAIR_SHADE = Color("#a290bd")
const HAIR_DARK = Color("#786891")
var root = "C:/nikke-playground/docs/art/pixel/"
var output = root + "garden-body-walk-128-v1/"

func blank():
	return Image.create(SIZE, SIZE, false, Image.FORMAT_RGBA8)

func over(dst:Image, src:Image):
	dst.blend_rect(src, RECT, Vector2i.ZERO)

func shape(rows:Array, dy:int = 0):
	# Integer scanline ends. No rotation, subpixels or filtered edges.
	var m = blank()
	for k in range(1, rows.size()):
		var a = rows[k-1]
		var b = rows[k]
		for y in range(int(a[0]),int(b[0])+1):
			var t = float(y-a[0]) / float(b[0]-a[0])
			var l = roundi(lerpf(a[1], b[1], t))
			var r = roundi(lerpf(a[2], b[2], t))
			m.fill_rect(Rect2i(l, y+dy, r-l+1, 1), Color.WHITE)
	return m

func inside(m:Image, p:Vector2i):
	return m.get_pixelv(p).a > 0.5

func edge(m:Image, p:Vector2i):
	for v in DIRS:
		if not inside(m,p+v): return true
	return false

func tint(m:Image, color:Color, shadow:Color, shine:Color, outline:Color = INK):
	var result = blank()
	var box = m.get_used_rect()
	for y in range(box.position.y,box.end.y):
		for x in range(box.position.x,box.end.x):
			var p = Vector2i(x,y)
			if not inside(m,p): continue
			var c = color
			if edge(m,p): c = outline
			elif not inside(m,p+Vector2i(2,0)) or not inside(m,p+Vector2i(0,2)): c = shadow
			elif not inside(m,p+Vector2i(-2,0)) or not inside(m,p+Vector2i(0,-2)): c = shine
			result.set_pixelv(p,c)
	return result

func limb(data, side:String, arm:bool):
	var m = shape(data[side+("A" if arm else "L")])
	var base = tint(m, SKIN, TAN, LIGHT)
	var color = RED if side=="L" else BLUE
	var trial = tint(m, color, color, color)
	if arm:
		var cutoff = int(data.cuffs[0 if side=="L" else 1])
		var box = m.get_used_rect()
		for y in range(box.position.y,box.end.y):
			for x in range(box.position.x,box.end.x):
				var p = Vector2i(x,y)
				if not inside(m,p) or edge(m,p): continue
				var outer = x < box.position.x + box.size.x/2
				var line_y = cutoff + int(outer == (box.position.x<65))
				# The upward-bent arm goes from a low shoulder to a high hand.
				var up = int(data.hands[0 if side=="L" else 1][1]) < cutoff
				if up:
					var across = x - (55 if box.position.x<65 else 79)
					if abs(across)==0: trial.set_pixelv(p,TRIM)
					if (across>=0)==(box.position.x<65):
						base.set_pixelv(p, MID if across==0 else CLOTH)
				else:
					if y==line_y: trial.set_pixelv(p,TRIM)
					if y<=line_y: base.set_pixelv(p, MID if y==line_y else CLOTH)
	return [base,trial]

func shoe(data, side:String, back:bool):
	var m = shape(data[side+"F"])
	var color = RED if side=="L" else BLUE
	var trial = tint(m,color,color,color)
	var base = tint(m, MID,DARK,CLOTH)
	var b = m.get_used_rect()
	# Raised rear heel faces the viewer. Keep the sloping rim of the sole visible.
	var raised = back and b.size.y>=12
	for y in range(b.position.y,b.end.y):
		for x in range(b.position.x,b.end.x):
			var p=Vector2i(x,y)
			if not inside(m,p) or edge(m,p): continue
			var u=x-b.position.x
			var v=y-b.position.y
			if raised:
				if u < b.size.x-3 and v >= 2+maxi(0,u-5)/2:
					base.set_pixelv(p, LINE if u<3 or y==b.end.y-2 else DARK)
			elif y==b.end.y-2 or not inside(m,p+Vector2i(0,2)):
				base.set_pixelv(p,DARK)
			elif v<=3 and u>3 and u<b.size.x-3:
				base.set_pixelv(p,CLOTH)
	return [base,trial]

func uniform(target, bob:int, data):
	var collar = shape(target.collar,bob)
	var shirt = shape(target.tunic,bob)
	var base = tint(shirt,CLOTH,MID,CLOTH)
	# Collar and neck are continuous. Keep the outer contour around the nape.
	var skin = tint(collar,SKIN,TAN,TAN,LINE)
	over(base,skin)
	var b=shirt.get_used_rect()
	for x in range(b.position.x,b.end.x):
		var py=int(target.pelvis[2])+bob-4
		if inside(shirt,Vector2i(x,py)) and not edge(shirt,Vector2i(x,py)):
			base.set_pixel(x,py,Color("#afa9b6"))
	# A short seam points towards the knee. Keep the two hips legible under the shirt.
	var seam = int(target.neck[0])-1
	var lean = clampi(roundi((data.knee[1][0]-seam)/5.0),-2,2)
	for k in range(4):
		var y=b.end.y-5+k
		var x=seam+roundi(lean*k/3.0)
		base.set_pixel(x,y,MID if k<2 else DARK)
	var skirt = shape(target.skirt,bob)
	var trial = tint(skirt,SKIRT,SKIRT,SKIRT)
	return [base,trial]

func silhouette(d:String):
	# Split the standing ALPHA only, before bob. The flat source cut at y80 contains
	# arm and chest pixels, so the tail follows the actual outer contour past y79.
	var idle = Image.load_from_file(root+"snow-white-idle-v1/idle-"+d+".png")
	var dome = blank()
	var tail = blank()
	var front = blank()
	var se = d=="se"
	var chin = shape([[59,37,83],[61,40,82],[63,45,80],[64,48,77],[65,54,74],[66,60,71],[67,63,68]] if se else [[59,40,85],[62,41,84],[64,43,82],[65,45,81],[67,49,76],[69,57,73],[70,61,70]])
	var left = [60,60,60,59,57,55,53,52,51,49,49,49,48,47,47,46,44,44,43]
	var right = [[72,83],[71,83],[73,83],[74,83],[75,83],[76,82],[76,80],[77,80],[78,79]]
	var fall = [72,71,70,70,70,70,70,69,69,69,68,68,68,67,66,65,63,60,56,52,48]
	for y in range(89):
		for x in range(28,90):
			var p = Vector2i(x,y)
			if idle.get_pixelv(p).a < 0.5: continue
			if y<60 or inside(chin,p): dome.set_pixelv(p,Color.WHITE)
			if y<68:
				tail.set_pixelv(p,Color.WHITE)
			elif se:
				if y<=86 and x<=left[y-68]: tail.set_pixelv(p,Color.WHITE)
				if y<=76 and x>=(70 if y==68 else right[y-68][0]) and x<=right[y-68][1]:
					front.set_pixelv(p,Color.WHITE)
				if y<=72 and x>=51+(y-68) and x<=59: front.set_pixelv(p,Color.WHITE)
			elif x<=fall[y-68]:
				tail.set_pixelv(p,Color.WHITE)
				if x>=47+maxi(0,y-77) and x<=fall[y-68] and y<=85:
					front.set_pixelv(p,Color.WHITE)
	var head = tint(dome,CLOTH,MID,CLOTH)
	var back_hair = tint(tail,HAIR_SHADE,HAIR_DARK,HAIR_SHADE)
	# Front hair joins the head in one silhouette. No facial or costume artwork.
	var cap = blank()
	over(cap,dome)
	over(cap,front)
	# The shoulder-side tip must join the outer silhouette above row 68.
	for y in range(60,68):
		for x in range(40,86):
			if inside(tail,Vector2i(x,y)) and (x>=51 if se else x>=47):
				cap.set_pixel(x,y,Color.WHITE)
	var hair=tint(cap,LILAC,HAIR_SHADE,LILAC)
	return [head,back_hair,hair]

func shift(src:Image,dy:int):
	var r = blank()
	r.blit_rect(src,RECT,Vector2i(0,dy))
	return r

func guide(spec,target):
	var source=Image.load_from_file(root+spec.source)
	var size=int(target.ref[0])
	source.resize(size,size,Image.INTERPOLATE_NEAREST)
	var r=blank()
	r.blit_rect(source,Rect2i(0,0,size,size),Vector2i(target.ref[1],target.ref[2]))
	return r

func clean_under(layer:Image, above:Image):
	# A garment never paints through a foreground pixel of the locked composite.
	var b = layer.get_used_rect()
	for y in range(b.position.y,b.end.y):
		for x in range(b.position.x,b.end.x):
			if above.get_pixel(x,y).a>0.5: layer.set_pixel(x,y,Color.TRANSPARENT)

func compose(data,spec,target,heads,back):
	var bob=int(spec.bob)
	var head=shift(heads[0],bob)
	var hair=shift(heads[2],bob)
	var tail=shift(heads[1],bob)
	var far_a=limb(data,"L",true)
	var near_a=limb(data,"R",true)
	var far_l=limb(data,"L",false)
	var near_l=limb(data,"R",false)
	var far_f=shoe(data,"L",back)
	var near_f=shoe(data,"R",back)
	var torso=uniform(target,bob,data)
	for i in range(2):
		over(far_l[i],far_f[i])
		over(near_l[i],near_f[i])
	var base = blank()
	for body in [far_a[0],far_l[0],near_l[0],torso[0],near_a[0],head]:
		over(base,body)
	# Close one-dot gaps at touching outlines. Leave the larger negative spaces
	# between the bent forearm, shoulder and chest transparent.
	var f=int(spec.frame)-1
	var joins = [[],[],[[55,83],[54,85],[59,103],[59,104],[60,105]],[[55,83],[54,85]]]
	if back: joins=[[[76,83],[79,90]],[[76,82]],[[56,84]],[]]
	for pt in joins[f]: base.set_pixel(pt[0],pt[1],INK)
	# The long hair is one rigid part. Arm and skirt cels sit above it, the crown
	# and locks below the cheek sit in front. No frame-dependent cuts in either.
	var far = far_a[1]
	over(far,far_l[1])
	for blocker in [near_l[0],torso[0],near_a[0],head]:
		clean_under(far,blocker)
	for blocker in [torso[0],near_a[0],head,torso[1]]:
		clean_under(near_l[1],blocker)
	clean_under(near_a[1],head)
	return [base,tail,far,torso[1],near_l[1],near_a[1],hair,blank()]

func setup(api,project,names):
	var raw = api.raw_api
	while project.frames.size()<4:
		raw.project.add_new_frame(project.frames.size()-1)
	while project.layers.size()<names.size():
		raw.project.add_new_layer(project.layers.size()-1,names[project.layers.size()],0)
	for i in range(names.size()):
		project.layers[i].index = i
		project.layers[i].name = names[i]
		project.layers[i].locked = false
		project.layers[i].visible = true
	project.order_layers()
	project.fps=6

func run(api,image:Image,project,params:Dictionary):
	var name = str(project.name)
	if not name.begins_with("walk128-R1-") or project.size!=Vector2i(128,128):
		return "Select a new 128x128 walk128-R1-{base|test}-{se|ne|sw|nw} canvas."
	var direction = name.right(2)
	var mirror = direction in ["sw","nw"]
	var d = "ne" if direction in ["ne","nw"] else "se"
	var bare = "-base-" in name
	var path = output+("base-" if bare else "test-")+direction
	var info=JSON.parse_string(FileAccess.get_file_as_string(output+"frames.json"))
	var poses=JSON.parse_string(FileAccess.get_file_as_string(output+"source/contours.json"))
	var target=info.targets[d]
	var names=["베이스","참고 96px · 숨김"] if bare else info.layers
	if project.layers.size()>names.size() or project.frames.size()>4: return "Wrong project"
	setup(api,project,names)
	var heads=silhouette(d)
	var report=[]
	for n in range(4):
		var spec=info.frames[d][n]
		var layers=compose(poses[d][n],spec,target,heads,d=="ne")
		if bare: layers=[layers[0],guide(spec,target)]
		var trial=blank()
		for i in range(layers.size()):
			var cel=project.frames[n].cels[i]
			var pic=layers[i]
			if mirror: pic.flip_x()
			# Test projects use the separately exported, unmodified native base frame.
			if not bare and i==0:
				var locked=Image.load_from_file(output+"base-"+direction+"-"+str(n+1)+".png")
				if locked.get_data()!=pic.get_data(): return "Source base mismatch"
				pic=locked
			cel.get_image().blit_rect(pic,RECT,Vector2i.ZERO)
			cel.update_texture()
			if i==0 or not bare: over(trial,pic)
		trial.save_png(path+"-"+str(n+1)+".png")
		report.append(str(trial.get_used_rect()))
	if bare:
		project.layers[1].visible=false
		project.layers[1].locked=true
	project.layers[0].locked=true
	project.current_layer=0 if bare else 3
	project.current_frame=0
	api.raw_api.project.select_cels([[0,project.current_layer]])
	# The bridge commits its input cel at the end, too.
	image.blit_rect(project.frames[0].cels[0].get_image(),RECT,Vector2i.ZERO)
	return {"file":path,"bounds":report,"layers":names,"fps":project.fps}
