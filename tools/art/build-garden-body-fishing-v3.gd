var root='C:/nikke-playground/docs/art/pixel/garden-body-fishing-v3/'
func nearest(c:Color,palette:Array,cache:Dictionary)->Color:
	var key=c.to_rgba32()
	if cache.has(key):return cache[key]
	var best=palette[0];var score=100.0
	for p in palette:
		var value=pow(c.r-p.r,2)*0.3+pow(c.g-p.g,2)*0.5+pow(c.b-p.b,2)*0.2
		if value<score:score=value;best=p
	cache[key]=best;return best
func run(api,image:Image,project,params:Dictionary):
	var d=str(params.get('dir','ne'))
	var src=Image.load_from_file(root+'source-compact-pose.png')
	var palette=[];var cache={}
	for hex in JSON.parse_string(FileAccess.get_file_as_string('C:/nikke-playground/docs/art/pixel/garden-body-base-v2/palette.json')):palette.append(Color(hex))
	var full=api.create_image(128,128)
	# Uniform full-body sampling; no separate head/torso/arm splice, warp, rotation or limb stamping.
	# Common base remains at native pixel scale, with 16px canvas padding for the rod tip.
	var center=420.0 if d=='se' else 1220.0
	for y in range(128):
		for x in range(128):
			var sx=int(round(center+(x-63)*9.1));var sy=int(round(73+(y-21)*9.1))
			if sy<0 or sy>=src.get_height():continue
			if (d=='se' and (sx<100 or sx>940)) or (d=='ne' and (sx<960 or sx>1730)):continue
			var c=src.get_pixel(sx,sy)
			if c.a>=0.75:full.set_pixel(x,y,nearest(c,palette,cache))
	full.save_png(root+'full-'+d+'.png')
	var ref=Image.load_from_file('C:/nikke-playground/docs/art/pixel/garden-body-base-v2/base-idle-se.png' if d=='se' else 'C:/nikke-playground/docs/art/pixel/garden-friends-base-walk-v2/base-idle-ne.png')
	var padded=api.create_image(128,128);padded.blit_rect(ref,Rect2i(0,0,96,96),Vector2i(16,16));padded.save_png(root+'idle-'+d+'.png')
	var proof=api.create_image(128,128);proof.fill(Color('#dfe6d4'));proof.blend_rect(full,Rect2i(0,0,128,128),Vector2i.ZERO);proof.resize(768,768,Image.INTERPOLATE_NEAREST);proof.save_png(root+'preview-'+d+'-6x.png')
	project.layers[0].name='낮게 모아 잡기 · 전신 원화'
	return full
