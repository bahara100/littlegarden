var root='C:/nikke-playground/docs/art/pixel/garden-body-fishing-v1/'
var refs={'se':'C:/nikke-playground/docs/art/pixel/garden-body-base-v2/base-idle-se.png','ne':'C:/nikke-playground/docs/art/pixel/garden-friends-base-walk-v2/base-idle-ne.png'}
func nearest(c:Color,palette:Array,cache:Dictionary)->Color:
	var k=c.to_rgba32()
	if cache.has(k):return cache[k]
	var score=100.0;var best=palette[0]
	for p in palette:
		var v=pow(c.r-p.r,2)*0.3+pow(c.g-p.g,2)*0.5+pow(c.b-p.b,2)*0.2
		if v<score:score=v;best=p
	cache[k]=best;return best
func run(api,image:Image,project,params:Dictionary):
	var d=str(params.get('dir','se'))
	var original=Image.load_from_file(refs[d])
	var src=Image.load_from_file(root+'source-pose-draft.png')
	var revised=Image.load_from_file(root+'source-rear-grip-edit.png')
	var palette=[]
	for hex in JSON.parse_string(FileAccess.get_file_as_string('C:/nikke-playground/docs/art/pixel/garden-body-base-v2/palette.json')):palette.append(Color(hex))
	var head=api.create_image(96,96);head.blit_rect(original,Rect2i(0,0,96,52),Vector2i.ZERO)
	# Old row52/53 includes flared sleeve roots; preserve just the connected central neck.
	head.blit_rect(original,Rect2i(44,52,12,2),Vector2i(44,52))
	var lower=api.create_image(96,96);lower.blit_rect(original,Rect2i(0,75,96,21),Vector2i(0,75))
	var body=api.create_image(96,96);var guide=api.create_image(96,96);var cache={}
	var center=450 if d=='se' else 1220
	for y in range(25,75):
		for x in range(28,94):
			var sx=int(round(center+(x-48)*9.8));var sy=int(round(480+(y-55)*9.8))
			var c=src.get_pixel(sx,sy)
			if c.a<0.75:continue
			# Only the exposed guide shaft lives above the shoulder line.
			if y<54:
				if x>=68 and x+y>=112 and x+y<=124:guide.set_pixel(x,y,nearest(c,palette,cache))
			else:body.set_pixel(x,y,nearest(c,palette,cache))
	if d=='ne':
		# The far forearm passes behind the back. Only its lower gripping hand emerges.
		# Move the actual generated hand 2px along the same shaft (right/up), so it clears the torso.
		var hand_rows={65:[53,59],66:[53,59],67:[53,59],68:[53,58],69:[53,56],70:[54,55]}
		for y in hand_rows:
			for x in range(hand_rows[y][0],hand_rows[y][1]+1):
				var c=revised.get_pixel(int(round(center+(x-48)*9.8)),int(round(480+(y-55)*9.8)))
				if c.a>=0.75:body.set_pixel(x+2,y-2,nearest(c,palette,cache))
	# No head/body motion: reuse exact approved head and planted lower legs.
	var full=lower.duplicate();full.blend_rect(body,Rect2i(0,0,96,96),Vector2i.ZERO);full.blend_rect(guide,Rect2i(0,0,96,96),Vector2i.ZERO);full.blend_rect(head,Rect2i(0,0,96,96),Vector2i.ZERO)
	for part in ['head','lower','body','guide','full']:
		var value=head if part=='head' else lower if part=='lower' else body if part=='body' else guide if part=='guide' else full
		value.save_png(root+part+'-'+d+'.png')
	var proof=api.create_image(96,96);proof.fill(Color('#dfe6d4'));proof.blend_rect(full,Rect2i(0,0,96,96),Vector2i.ZERO);proof.resize(576,576,Image.INTERPOLATE_NEAREST);proof.save_png(root+'preview-'+d+'-6x.png')
	return {'direction':d,'canvas':96,'upperBodySource':'AI pose draft + native palette mapping','headAndFeet':'exact approved base pixels'}
