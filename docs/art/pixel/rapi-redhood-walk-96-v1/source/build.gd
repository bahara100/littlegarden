# Pixelorama / PixMcpBridge. Run on a fresh transparent 128x128 project.
# params.root is the absolute rapi-redhood-walk-96-v1 directory.
const CODES = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
const NAMES = ["베이스","뒤쪽","먼 팔다리 옷","몸통 옷","가까운 다리 옷","가까운 팔 옷·장비","머리","앞쪽 가림"]

func read_png(path):
	var pic = Image.load_from_file(path)
	pic.convert(Image.FORMAT_RGBA8)
	return pic

func span(dst, src, y, x0, x1, dy):
	dst.blit_rect(src,Rect2i(x0,y,x1-x0+1,1),Vector2i(x0,y+dy))

# Each row starts with its canvas x. A dot skips a pixel. No transforms.
func paint(dst, inks, y, rows):
	y = int(y)
	for row in rows.split(" ",false):
		var x = int(row.left(2))
		for c in row.substr(2):
			if c != ".": dst.set_pixel(x,y,inks[c])
			x+=1
		y+=1

func dress(cels, idle, hair, body, inks, data, f, dy):
	var back = cels[1]
	var far = cels[2]
	var coat = cels[3]
	var near = cels[4]
	var arm = cels[5]
	var head = cels[6]
	var front = cels[7]
	head.blit_rect(idle,Rect2i(0,0,128,74),Vector2i(0,dy))
	# Continue the locks behind the original sleeves. The upper edges
	# are overwritten by the exact approved hair pixels below.
	paint(back,inks,78+dy,data.back_l)
	paint(back,inks,78+dy,data.back_r)
	for y in range(74,92):
		var left_limit = [50,51,52,53,52,49,48,47,46,46,48,48,47,47,46,46,45,45][y-74]
		var right_start = [73,73,74,75,75,80,80,81,82,83,82,81,81,81,82,83,90,90][y-74]
		span(back,hair,y,0,left_limit,dy)
		span(back,hair,y,right_start,127,dy)
	for pt in [Vector2i(52,78),Vector2i(86,84)]:
		back.set_pixel(pt.x,pt.y+dy,body.get_pixelv(pt))
	for y in range(74,81):
		span(front,idle,y,[51,52,53,54,53,56,57][y-74],[59,59,57,58,58,59,57][y-74],dy)
	# Collar to buckle is a single rigid section. The skirt retains the
	# two red inserts and its alternating pleats up to the turned hem.
	for y in range(74,99):
		var x0 = [60,58,58,59,59,60,58,59,59,59,59,59,58,58,58,57,57,57,56,56,55,55,55,55,55][y-74]
		var x1 = [72,72,73,74,74,74,74,75,76,76,76,75,75,75,75,75,75,75,76,76,76,76,76,76,75][y-74]
		span(coat,idle,y,x0,x1,dy)
	var mark = data.frames[f]
	paint(coat,inks,79+dy,mark.jacket)
	paint(coat,inks,88+dy,mark.side)
	paint(coat,inks,96+dy,mark.hem)
	paint(far,inks,mark.left_arm_y,mark.left_arm)
	paint(arm,inks,mark.right_arm_y,mark.right_arm)
	# Leg maps include the contour. Clip only at the hem or at the
	# transparent edge of the actual locked base.
	paint(far,inks,mark.left_leg_y,mark.left_leg)
	paint(near,inks,mark.right_leg_y,mark.right_leg)
	for y in range(95,116):
		for x in range(44,91):
			if cels[0].get_pixel(x,y).a == 0:
				near.set_pixel(x,y,Color.TRANSPARENT)
				far.set_pixel(x,y,Color.TRANSPARENT)
			if coat.get_pixel(x,y).a == 1:
				near.set_pixel(x,y,Color.TRANSPARENT)

func run(api,image:Image,project,params:Dictionary):
	if image.get_used_rect().has_area() or project.size != Vector2i(128,128) or project.frames.size()!=1 or project.layers.size()!=1:
		return "Start with a new, empty 128x128 tab"
	var out = str(params.root).trim_suffix("/")+"/"
	var ref = out.trim_suffix("/").get_base_dir()+"/rapi-redhood-idle-96-v3/"
	var idle = read_png(ref+"idle-se.png")
	var hair = read_png(ref+"head-se.png")
	var body = read_png(ref+"body-se.png")
	var pal = JSON.parse_string(FileAccess.get_file_as_string(ref+"source/palette.json")).colours
	var guide = JSON.parse_string(FileAccess.get_file_as_string(out+"guide/frames.json"))
	var data = JSON.parse_string(FileAccess.get_file_as_string(out+"source/rows.json"))
	var inks = {"_":Color.TRANSPARENT}
	for i in range(pal.size()): inks[CODES[i]]=Color.from_string(pal[i],Color.TRANSPARENT)
	var raw = api.raw_api
	while project.frames.size()<4: raw.project.add_new_frame(project.frames.size()-1)
	while project.layers.size()<8: raw.project.add_new_layer(project.layers.size()-1,NAMES[project.layers.size()],0)
	for i in range(8):
		project.layers[i].index=i
		project.layers[i].name=NAMES[i]
	project.order_layers()
	project.fps=guide.fps
	for f in range(4):
		var base = project.frames[f].cels[0]
		base.get_image().blit_rect(read_png(out+"guide/base-se-"+str(f+1)+".png"),Rect2i(0,0,128,128),Vector2i.ZERO)
		base.update_texture()
	project.layers[0].locked=true
	project.layers[0].visible=false
	var sheet=Image.create(512,128,false,Image.FORMAT_RGBA8)
	for f in range(4):
		var cels=[]
		for cel in project.frames[f].cels: cels.append(cel.get_image())
		dress(cels,idle,hair,body,inks,data,f,int(guide.frames.se[f].headMove[1]))
		var result=Image.create(128,128,false,Image.FORMAT_RGBA8)
		for i in range(1,8):
			project.frames[f].cels[i].update_texture()
			result.blend_rect(cels[i],Rect2i(0,0,128,128),Vector2i.ZERO)
		result.save_png(out+"walk-se-"+str(f+1)+".png")
		sheet.blit_rect(result,Rect2i(0,0,128,128),Vector2i(128*f,0))
	sheet.save_png(out+"walk-se.png")
	project.current_frame=0
	project.current_layer=3
	# The bridge commits its target cel again after run(). Give it the
	# populated first base instead of the initially empty working image.
	return read_png(out+"guide/base-se-1.png")
