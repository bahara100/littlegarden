# Whole-body normalization of the built-in image generation draft inside Pixelorama.
# Existing 128px / 160px projects and runtime images are read only.
var root = 'C:/nikke-playground/docs/art/pixel/snow-white-idle-256-v1/'

func run(api, image:Image, project, params:Dictionary):
	var src = Image.load_from_file(root+'source-ai.png')
	var crop = src.get_region(Rect2i(11,299,698,1357))
	crop.resize(111,216,Image.INTERPOLATE_NEAREST)
	var colors = JSON.parse_string(FileAccess.get_file_as_string('C:/nikke-playground/docs/art/pixel/snow-white-idle-v1/palette.json'))
	colors.append_array(['#c7bfd6','#b0a7c1','#9a91ad','#ddd6e9','#f0edf5','#6d6580','#24212e','#302c3c','#484257','#59516a','#ffe1ce','#f6c6ad','#eeb59b','#d99d89','#c89b34','#ffe47a'])
	FileAccess.open(root+'palette.json',FileAccess.WRITE).store_string(JSON.stringify(colors))
	var palette = []
	for hex in colors:
		palette.append(Color(hex))
	var full = api.create_image(256,256)
	var cache = {}
	for y in range(216):
		for x in range(111):
			var c = crop.get_pixel(x,y)
			if c.a < 0.65: continue
			c.a=1
			var key = c.to_rgba32()
			if not cache.has(key):
				var score = 100.0
				var best = palette[0]
				for p in palette:
					var distance = pow(c.r-p.r,2)*0.3 + pow(c.g-p.g,2)*0.5 + pow(c.b-p.b,2)*0.2
					if distance<score:
						score=distance
						best=p
				cache[key]=best
			full.set_pixel(x+72,y+20,cache[key])
	full.save_png(root+'idle-se.png')
	var preview = full.duplicate()
	preview.resize(768,768,Image.INTERPOLATE_NEAREST)
	preview.save_png(root+'preview-se-3x.png')
	return full
