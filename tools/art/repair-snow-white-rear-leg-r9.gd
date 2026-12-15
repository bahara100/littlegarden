var root='C:/nikke-playground/docs/art/pixel/snow-white-walk-v1/'

func make_leg(api,dx:int,dy:int)->Image:
	var base=Image.load_from_file(root+'base-ne-3.png')
	var leg=api.create_image(128,128)
	# Actual rear-contact3 silhouette, from the right hip to the trailing sole.
	var bounds={85:[60,72],86:[60,72],87:[60,72],88:[60,71],89:[59,70],90:[58,69],91:[57,68],92:[56,68],93:[56,67],94:[55,67],95:[53,66],96:[52,66],97:[52,65],98:[51,64],99:[51,64],100:[51,63],101:[51,63],102:[51,64],103:[52,64],104:[52,64],105:[52,64],106:[53,64],107:[53,63],108:[54,62],109:[55,61]}
	var ink=Color('#1c1927')
	for y in bounds:
		var row=bounds[y]
		for x in range(row[0],row[1]+1):
			var c=base.get_pixel(x,y)
			if c.a<0.9:continue
			var outline=c.r<0.27 and c.g<0.18
			var color=ink
			if not outline:
				if y<94:
					color=Color('#f8ccb8') if x<row[1]-2 else Color('#e7a895')
					# Anatomical right thigh bandage, following the same diagonal thigh.
					if y>=87 and y<=89:color=Color('#f8f5fc') if y==87 else Color('#d8d0e3') if y==88 else Color('#ece6f3')
				elif y<96:
					# Long black boot: knee rim, shin panel, then ankle rather than a sideways bend.
					var t=float(x-row[0])/max(1,row[1]-row[0])
					color=Color('#514b60') if t<0.3 else Color('#2c2837') if t<0.72 else Color('#756d84')
					if y==94:color=Color('#756d84') if t<0.75 else Color('#a39ab1')
				elif y<99:
					# Preserve the base's clear ankle/sole break with Snow's silver boot trim.
					var lum=(c.r+c.g+c.b)/3.0
					color=Color('#a39ab1') if lum>0.64 else Color('#756d84') if lum>0.45 else Color('#514b60') if lum>0.3 else Color('#2c2837')
				else:
					# Sole faces the viewer; the lighter right edge distinguishes its thickness.
					color=Color('#373342') if x<row[1]-3 else Color('#60596f') if x<row[1]-1 else Color('#8a829b')
			leg.set_pixel(x+dx,y+dy,color)
	return leg

func candidate(api,dx:int,dy:int,save_layers:bool=false)->Image:
	var body=Image.load_from_file(root+'before-rear-leg-r9/body-ne-3.png')
	# Replace the rejected trailing leg as one continuous limb, including its misplaced boot.
	for y in range(88,116):
		for x in range(44,84):body.set_pixel(x,y,Color(0,0,0,0))
	var far=Image.load_from_file(root+'before-rear-leg-r9/rear-leg-forward-behind.png')
	body.blend_rect(far,Rect2i(0,0,128,128),Vector2i.ZERO)
	var original=Image.load_from_file(root+'before-rear-leg-r8/body-ne-3.png')
	body.blit_rect(original,Rect2i(68,96,16,8),Vector2i(68,96))
	var leg=make_leg(api,dx,dy)
	if save_layers:
		leg.save_png(root+'rear-leg-backward-front.png')
		far.blit_rect(original,Rect2i(68,96,16,8),Vector2i(68,96));far.save_png(root+'rear-leg-forward-behind.png')
	body.blend_rect(leg,Rect2i(0,0,128,128),Vector2i.ZERO)
	# Keep the metal hip panel over the root of the dressed base thigh.
	for y in range(85,89):
		for x in range(64,73):
			var c=original.get_pixel(x,y)
			if c.a>0.9 and c.b>c.r-0.03:body.set_pixel(x,y,c)
	return body

func run(api,image:Image,project,params:Dictionary):
	for dx in [3,5]:
		var body=candidate(api,dx,2)
		var full=body.duplicate();full.blend_rect(Image.load_from_file(root+'head-ne-3.png'),Rect2i(0,0,128,128),Vector2i.ZERO)
		var proof=api.create_image(128,128);proof.fill(Color('#dfe6d4'));proof.blend_rect(full,Rect2i(0,0,128,128),Vector2i.ZERO);proof.resize(512,512,Image.INTERPOLATE_NEAREST)
		proof.save_png(root+'rear-leg-r9-candidate-'+str(dx)+'.png')
	if params.get('commit',false):
		var body=candidate(api,5,2,true)
		var full=body.duplicate();full.blend_rect(Image.load_from_file(root+'head-ne-3.png'),Rect2i(0,0,128,128),Vector2i.ZERO)
		body.save_png(root+'body-ne-3.png');full.save_png(root+'frame-ne-3.png')
		var mirror=full.duplicate();mirror.flip_x();mirror.save_png(root+'frame-nw-3.png')
		for part in ['body','frame']:
			var sheet=Image.load_from_file(root+part+'-sheet-ne.png');sheet.blit_rect(body if part=='body' else full,Rect2i(0,0,128,128),Vector2i(256,0));sheet.save_png(root+part+'-sheet-ne.png')
		var contact=api.create_image(256,256)
		for i in range(4):contact.blit_rect(Image.load_from_file(root+'frame-ne-'+str(i+1)+'.png'),Rect2i(0,0,128,128),Vector2i(i%2*128,i/2*128))
		contact.resize(768,768,Image.INTERPOLATE_NEAREST);contact.save_png(root+'contact-ne-3x.png')
		var compare=api.create_image(384,128);compare.fill(Color('#dfe6d4'))
		compare.blend_rect(Image.load_from_file(root+'base-ne-3.png'),Rect2i(0,0,128,128),Vector2i.ZERO)
		compare.blend_rect(Image.load_from_file(root+'before-rear-leg-r9/frame-ne-3.png'),Rect2i(0,0,128,128),Vector2i(128,0))
		compare.blend_rect(full,Rect2i(0,0,128,128),Vector2i(256,0));compare.resize(1152,384,Image.INTERPOLATE_NEAREST);compare.save_png(root+'rear-leg-r9-base-before-after.png')
		return body
	return {'candidates':[3,5],'poseSource':'actual base-ne-3'}
