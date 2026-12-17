# R2, Pixelorama 1.2.3. Source pixels belong to the previous locked projects.
# Each key has independent pixel runs in torso.pixels and skirt.pixels.
const RECT=Rect2i(0,0,128,128)
const PAINT={
	"k":Color("#27052d"),"v":Color("#593950"),"d":Color("#695b74"),
	"m":Color("#938a9a"),"a":Color("#afa9b6"),"c":Color("#bfbbc5"),
	"h":Color("#fde4c7"),"s":Color("#fcd8b7"),"t":Color("#fcc09a"),
	"w":Color("#938a9a"),"j":Color("#574865"),".":Color(0,0,0,0)}
const RED=Color("#ee3c51")
const BLUE=Color("#2479ec")
const TRIM=Color("#fff0d5")
var output="C:/nikke-playground/docs/art/pixel/garden-body-walk-128-v1/"
var archive=output+"before-torso-r2/"

func blank():
	return Image.create(128,128,false,Image.FORMAT_RGBA8)

func read_layer(book,n,layer):
	var bytes=book.read_file("image_data/frames/%d/layer_%d"%[n+1,layer+1])
	return Image.create_from_data(128,128,false,Image.FORMAT_RGBA8,bytes)

func hand_mask(layers,spec):
	var protected=blank()
	for side in range(2):
		var region=spec.protectedHands[side]
		var layer=layers[2 if side==0 else 5]
		for y in range(region[1],region[3]+1):
			for x in range(region[0],region[2]+1):
				if layer.get_pixel(x,y).a>0: protected.set_pixel(x,y,Color.WHITE)
	return protected

# Transcribe horizontal pencil strokes at their exact coordinates. No interpolation.
func paint(layers,protected,spec,key,is_skirt):
	var path=output+"source/"+("skirt" if is_skirt else "torso")+".pixels"
	var active=false
	for raw in FileAccess.get_file_as_string(path).split("\n",false):
		var line=raw.strip_edges()
		if line.begins_with("["):
			active=line=="["+key+"]"
			continue
		if not active or line.is_empty() or line.begins_with("#"): continue
		var row=line.split(" ",false)
		var y=int(row[0])
		if y>=int(spec.protectFromY): return false
		for i in range(1,row.size()-1):
			var start=int(row[i].left(-1))
			var end=int(row[i+1]) if i+1==row.size()-1 else int(row[i+1].left(-1))
			var pen=row[i].right(1)
			if pen=="-": continue
			if start>=end or not PAINT.has(pen.to_lower()): return false
			var ink=PAINT[pen.to_lower()]
			for x in range(start,end):
				if protected.get_pixel(x,y).a>0: continue
				if is_skirt:
					layers[3].set_pixel(x,y,ink)
					if ink.a>0: layers[4].set_pixel(x,y,Color(0,0,0,0))
				else:
					layers[0].set_pixel(x,y,ink)
					# Uppercase pixels describe the actual cap and cuff, including
					# the border against the chest. Lowercase replaces old arm fragments.
					if y<=83:
						layers[2].set_pixel(x,y,Color(0,0,0,0))
						layers[5].set_pixel(x,y,Color(0,0,0,0))
					if pen!=pen.to_lower():
						var left=(x>65)==key.begins_with("se")
						var col=RED if left else BLUE
						if pen=="W": col=TRIM
						if pen=="K" or pen=="V": col=PAINT.k
						layers[2 if left else 5].set_pixel(x,y,col)
	return true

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
	var name=str(project.name)
	if not name.begins_with("walk128-R2-") or project.size!=Vector2i(128,128): return "Wrong canvas"
	var direction=name.right(2)
	var mirror=direction in ["sw","nw"]
	var d=direction.left(1)+"e"
	var bare="-base-" in name
	var path=output+("base-" if bare else "test-")+direction
	var info=JSON.parse_string(FileAccess.get_file_as_string(output+"frames.json"))
	if info.revision!="R2": return "Run plan.py first"
	var names=["베이스","참고 96px · 숨김"] if bare else info.layers
	var book=ZIPReader.new()
	var guides=ZIPReader.new()
	if book.open(archive+"test-"+d+".pxo")!=OK or guides.open(archive+"base-"+d+".pxo")!=OK:
		return "Missing R1 projects"
	setup(api,project,names)
	for n in range(4):
		var spec=info.frames[d][n]
		var key=d+str(n+1)
		var layers=[]
		for j in range(8): layers.append(read_layer(book,n,j))
		var protected=hand_mask(layers,spec)
		if not paint(layers,protected,spec,key,false): return "Invalid torso row "+key
		if bare: layers=[layers[0],read_layer(guides,n,1)]
		elif not paint(layers,protected,spec,key,true): return "Invalid skirt row "+key
		var trial=blank()
		for i in range(layers.size()):
			var cel=project.frames[n].cels[i]
			var pic=layers[i]
			if mirror: pic.flip_x()
			if not bare and i==0:
				var locked=Image.load_from_file(output+"base-"+direction+"-"+str(n+1)+".png")
				if locked.get_data()!=pic.get_data(): return "Source base mismatch"
				pic=locked
			cel.get_image().blit_rect(pic,RECT,Vector2i.ZERO)
			cel.update_texture()
			if i==0 or not bare: trial.blend_rect(pic,RECT,Vector2i.ZERO)
		trial.save_png(path+"-"+str(n+1)+".png")
	book.close()
	guides.close()
	if bare:
		project.layers[1].visible=false
		project.layers[1].locked=true
	project.layers[0].locked=true
	project.current_layer=0 if bare else 3
	project.current_frame=0
	api.raw_api.project.select_cels([[0,project.current_layer]])
	return {"file":path,"layers":names,"fps":project.fps}
