# Pixelorama / PixMcpBridge. Run on a fresh transparent 128x128 project.
# params.root is the absolute rapi-redhood-walk-96-v1 directory.
const CODES = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
const NAMES = ["베이스","뒤쪽","먼 팔다리 옷","몸통 옷","가까운 다리 옷","가까운 팔 옷·장비","머리","앞쪽 가림"]

func read_png(path):
	var pic = Image.load_from_file(path)
	pic.convert(Image.FORMAT_RGBA8)
	return pic

# Each row starts with its canvas x. A dot skips a pixel. No transforms.
func paint(dst, inks, y, rows):
	y = int(y)
	for row in rows.split(" ",false):
		var x = int(row.left(2))
		for c in row.substr(2):
			if c != ".": dst.set_pixel(x,y,inks[c])
			x+=1
		y+=1

func dress(cels, hair, body, inks, mark, dy):
	var far = cels[2]
	var coat = cels[3]
	var near = cels[4]
	var arm = cels[5]
	var head = cels[6]
	var front = cels[7]
	head.blit_rect(hair,Rect2i(0,0,128,128),Vector2i(0,dy))

	# Fill the lining behind the locks before lifting the idle pleats.
	# The idle glove at the right edge does not belong to the jacket.
	coat.fill_rect(Rect2i(51,83+dy,25,10),inks["D"])
	coat.fill_rect(Rect2i(48,88+dy,28,5),inks["2"])
	for y in range(88,99):
		var end = [76,76,76,75,75,76,76,76,76,75,74][y-88]
		coat.blend_rect(body,Rect2i(48,y,end-47,1),Vector2i(48,y-2+dy))
	paint(coat,inks,90+dy,"76F 76DF 76DF 76DF 76F")
	paint(coat,inks,94+dy,mark.hem)

	# Independent foot paths. Keep the far boot behind the folded leg
	# in frame 4, including the section hidden by the raised sole.
	paint(far,inks,mark.left_leg_y,mark.left_leg)
	paint(near,inks,mark.right_leg_y,mark.right_leg)
	for y in range(92,116):
		for x in range(44,86):
			if not cels[0].get_pixel(x,y).a:
				far.set_pixel(x,y,Color.TRANSPARENT)
				near.set_pixel(x,y,Color.TRANSPARENT)
			if coat.get_pixel(x,y).a:
				near.set_pixel(x,y,Color.TRANSPARENT)

	# Rows already include the four-pixel arm drop. Only the exposed
	# edge of the far arm is needed. Split the near sleeve at the hair.
	var left = Image.create(128,128,false,Image.FORMAT_RGBA8)
	paint(left,inks,mark.left_arm_y,mark.left_arm)
	paint(arm,inks,mark.right_arm_y,mark.right_arm)
	for y in range(76,93):
		for x in range(44,57):
			if left.get_pixel(x,y).a and not head.get_pixel(x,y).a and not coat.get_pixel(x,y).a:
				far.set_pixel(x,y,left.get_pixel(x,y))
		for x in range(77,86):
			if arm.get_pixel(x,y).a and head.get_pixel(x,y).a:
				front.set_pixel(x,y,arm.get_pixel(x,y))
				arm.set_pixel(x,y,Color.TRANSPARENT)

func run(api,image:Image,project,params:Dictionary):
	if image.get_used_rect().has_area() or project.size != Vector2i(128,128) or project.frames.size()!=1 or project.layers.size()!=1:
		return "Start with a new, empty 128x128 tab"
	var out = str(params.root).trim_suffix("/")+"/"
	var ref = out.trim_suffix("/").get_base_dir()+"/rapi-redhood-idle-96-v3/"
	var hair = read_png(ref+"head-ne.png")
	var body = read_png(ref+"body-ne.png")
	var pal = JSON.parse_string(FileAccess.get_file_as_string(ref+"source/palette.json")).colours
	var guide = JSON.parse_string(FileAccess.get_file_as_string(out+"guide/frames.json"))
	var data = JSON.parse_string(FileAccess.get_file_as_string(out+"source/rows-ne.json"))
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
		base.get_image().blit_rect(read_png(out+"guide/base-ne-"+str(f+1)+".png"),Rect2i(0,0,128,128),Vector2i.ZERO)
		base.update_texture()
	project.layers[0].locked=true
	project.layers[0].visible=false
	var sheet=Image.create(512,128,false,Image.FORMAT_RGBA8)
	for f in range(4):
		var cels=[]
		for cel in project.frames[f].cels: cels.append(cel.get_image())
		dress(cels,hair,body,inks,data[f],int(guide.frames.ne[f].headMove[1]))
		var result=Image.create(128,128,false,Image.FORMAT_RGBA8)
		for i in range(1,8):
			project.frames[f].cels[i].update_texture()
			result.blend_rect(cels[i],Rect2i(0,0,128,128),Vector2i.ZERO)
		result.save_png(out+"walk-ne-"+str(f+1)+".png")
		sheet.blit_rect(result,Rect2i(0,0,128,128),Vector2i(128*f,0))
	sheet.save_png(out+"walk-ne.png")
	project.current_frame=0
	project.current_layer=3
	# The bridge commits its target cel again after run(). Give it the
	# populated first base instead of the initially empty working image.
	return read_png(out+"guide/base-ne-1.png")
