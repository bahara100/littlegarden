var root='C:/nikke-playground/docs/art/pixel/snow-white-walk-v1/'
func repair(body:Image):
	var original=Image.load_from_file(root+'before-pose-fixes-ne-4.png')
	# Actual bandage pixels wrongly removed in the initial NE4 ownership correction.
	var points=[[67,90],[68,90],[69,90],[70,90],[70,91],[71,91],[72,91],[71,92],[72,92],[72,93]]
	for p in points:body.set_pixel(p[0],p[1],original.get_pixel(p[0],p[1]))

func run(api,image:Image,project,params:Dictionary):
	var body=Image.load_from_file(root+'before-rear-bandage-r11/body-ne-4.png');repair(body)
	var full=body.duplicate();full.blend_rect(Image.load_from_file(root+'head-ne-4.png'),Rect2i(0,0,128,128),Vector2i.ZERO)
	var compare=api.create_image(64,32);compare.fill(Color('#dfe6d4'))
	compare.blend_rect(Image.load_from_file(root+'before-rear-bandage-r11/frame-ne-4.png'),Rect2i(51,80,32,32),Vector2i.ZERO)
	compare.blend_rect(full,Rect2i(51,80,32,32),Vector2i(32,0));compare.resize(768,384,Image.INTERPOLATE_NEAREST);compare.save_png(root+'rear-bandage-r11-before-after.png')
	if params.get('commit',false):
		body.save_png(root+'body-ne-4.png');full.save_png(root+'frame-ne-4.png')
		var mirror=full.duplicate();mirror.flip_x();mirror.save_png(root+'frame-nw-4.png')
		for part in ['body','frame']:
			var sheet=Image.load_from_file(root+part+'-sheet-ne.png');sheet.blit_rect(body if part=='body' else full,Rect2i(0,0,128,128),Vector2i(384,0));sheet.save_png(root+part+'-sheet-ne.png')
		var contact=api.create_image(256,256)
		for i in range(4):contact.blit_rect(Image.load_from_file(root+'frame-ne-'+str(i+1)+'.png'),Rect2i(0,0,128,128),Vector2i(i%2*128,i/2*128))
		contact.resize(768,768,Image.INTERPOLATE_NEAREST);contact.save_png(root+'contact-ne-3x.png')
		return body
	return {'restored':10,'source':'original NE4 bandage pixels','alphaAndPose':'unchanged'}
