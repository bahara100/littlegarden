# Pixelorama / PixMcpBridge. Run on a fresh transparent 128x128 project.
# params.root is the absolute anis-star-walk-96-v1 directory.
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

func dress(cels, hair, body, inks, data, f, dy):
	var far = cels[2]
	var coat = cels[3]
	var near = cels[4]
	var arm = cels[5]
	cels[6].blit_rect(hair,Rect2i(0,0,128,128),Vector2i(0,dy))
	var marks = data[f]
	# Idle y=74..96. Keep the original back, waist and pocket, cut off
	# the hanging sleeves. The jacket rides two rows higher than the hair.
	var starts = [61,60,54,54,53,53,54,55,55,56,56,56,56,55,55,55,55,55,55,54,53,54,54]
	var ends = [61,64,69,70,71,72,72,72,72,72,71,71,71,71,71,71,70,70,72,73,74,74,73]
	for y in range(74,97):
		span(coat,body,y,starts[y-74],ends[y-74],dy-2)
	coat.set_pixel(70,88+dy,inks["L"])
	coat.set_pixel(54,91+dy,inks["G"])
	for part in ["left_edge","right_edge","shorts"]:
		paint(coat,inks,marks[part][0],marks[part][1])
	# Arms use the guide at +5. Leg and shoe positions stay in canvas space.
	paint(far,inks,marks.left_arm[0],marks.left_arm[1])
	paint(arm,inks,marks.right_arm[0],marks.right_arm[1])
	paint(far,inks,marks.left_leg[0],marks.left_leg[1])
	paint(near,inks,marks.right_leg[0],marks.right_leg[1])

func run(api,image:Image,project,params:Dictionary):
	if image.get_used_rect().has_area() or project.size != Vector2i(128,128) or project.frames.size()!=1 or project.layers.size()!=1:
		return "Start with a new, empty 128x128 tab"
	var out = str(params.root).trim_suffix("/")+"/"
	var ref = out.trim_suffix("/").get_base_dir()+"/anis-star-idle-96-v1/"
	var guide_dir = out.trim_suffix("/").get_base_dir()+"/rapi-redhood-walk-96-v1/guide/"
	var hair = read_png(ref+"head-ne.png")
	var body = read_png(ref+"body-ne.png")
	var pal = JSON.parse_string(FileAccess.get_file_as_string(ref+"source/palette.json")).colours
	var guide = JSON.parse_string(FileAccess.get_file_as_string(guide_dir+"frames.json"))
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
		base.get_image().blit_rect(read_png(guide_dir+"base-ne-"+str(f+1)+".png"),Rect2i(0,0,128,128),Vector2i.ZERO)
		base.update_texture()
	project.layers[0].locked=true
	project.layers[0].visible=false
	var sheet=Image.create(512,128,false,Image.FORMAT_RGBA8)
	for f in range(4):
		var cels=[]
		for cel in project.frames[f].cels: cels.append(cel.get_image())
		dress(cels,hair,body,inks,data,f,int(guide.frames.ne[f].headMove[1]))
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
	return read_png(guide_dir+"base-ne-1.png")
