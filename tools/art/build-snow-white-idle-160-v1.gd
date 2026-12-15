# New coherent generated standing artwork, normalized inside Pixelorama.
# Existing 128px art is read only; this is not a scaled copy of it.
var root = 'C:/nikke-playground/docs/art/pixel/snow-white-idle-160-v1/'

func run(api, image:Image, project, params:Dictionary):
	var src = Image.load_from_file(root+'source-ai.png')
	var crop = src.get_region(Rect2i(279,94,568,1072))
	crop.resize(68,128,Image.INTERPOLATE_NEAREST)
	var palette = []
	for hex in JSON.parse_string(FileAccess.get_file_as_string('C:/nikke-playground/docs/art/pixel/snow-white-idle-v1/palette.json')):
		palette.append(Color(hex))
	var full = api.create_image(160,160)
	var cache = {}
	for y in range(128):
		for x in range(68):
			var c = crop.get_pixel(x,y)
			if c.a < 0.65: continue
			c.a=1
			var key = c.to_rgba32()
			if not cache.has(key):
				var score = 100.0
				var best = palette[0]
				for p in palette:
					var d = pow(c.r-p.r,2)*0.3 + pow(c.g-p.g,2)*0.5 + pow(c.b-p.b,2)*0.2
					if d<score:
						score=d
						best=p
				cache[key]=best
			full.set_pixel(x+38,y+16,cache[key])
	full.save_png(root+'idle-se.png')
	var preview = full.duplicate()
	preview.resize(640,640,Image.INTERPOLATE_NEAREST)
	preview.save_png(root+'preview-se-4x.png')
	var old = Image.load_from_file('C:/nikke-playground/docs/art/pixel/snow-white-idle-v1/idle-se.png')
	old.resize(160,160,Image.INTERPOLATE_NEAREST)
	old.save_png(root+'control-upscaled-160.png')
	return full
