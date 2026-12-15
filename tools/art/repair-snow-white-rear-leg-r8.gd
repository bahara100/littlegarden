var root='C:/nikke-playground/docs/art/pixel/snow-white-walk-v1/'
func run(api,image:Image,project,params:Dictionary):
	var body=Image.load_from_file(root+'before-rear-leg-r8/body-ne-3.png')
	var builder=GDScript.new()
	builder.source_code=FileAccess.get_file_as_string('C:/nikke-playground/tools/art/build-snow-white-walk-v1.gd')
	builder.reload();builder.new().repair_rear_leg_r8(body,2)
	var full=body.duplicate();full.blend_rect(Image.load_from_file(root+'head-ne-3.png'),Rect2i(0,0,128,128),Vector2i.ZERO)
	var proof=api.create_image(128,128);proof.fill(Color('#dfe6d4'));proof.blend_rect(full,Rect2i(0,0,128,128),Vector2i.ZERO)
	var close=proof.get_region(Rect2i(46,82,39,35));close.resize(468,420,Image.INTERPOLATE_NEAREST);close.save_png(root+'rear-leg-r8-close.png')
	proof.resize(512,512,Image.INTERPOLATE_NEAREST);proof.save_png(root+'rear-leg-r8-full.png')
	var compare=api.create_image(256,128);compare.fill(Color('#dfe6d4'))
	compare.blend_rect(Image.load_from_file(root+'before-rear-leg-r8/frame-ne-3.png'),Rect2i(0,0,128,128),Vector2i.ZERO)
	compare.blend_rect(full,Rect2i(0,0,128,128),Vector2i(128,0));compare.resize(1024,512,Image.INTERPOLATE_NEAREST);compare.save_png(root+'rear-leg-r8-before-after.png')
	if params.get('commit',false):
		body.save_png(root+'body-ne-3.png');full.save_png(root+'frame-ne-3.png')
		var mirrored=full.duplicate();mirrored.flip_x();mirrored.save_png(root+'frame-nw-3.png')
		for part in ['body','frame']:
			var sheet=Image.load_from_file(root+part+'-sheet-ne.png');sheet.blit_rect(body if part=='body' else full,Rect2i(0,0,128,128),Vector2i(256,0));sheet.save_png(root+part+'-sheet-ne.png')
		var contact=api.create_image(256,256)
		for i in range(4):contact.blit_rect(Image.load_from_file(root+'frame-ne-'+str(i+1)+'.png'),Rect2i(0,0,128,128),Vector2i(i%2*128,i/2*128))
		contact.resize(768,768,Image.INTERPOLATE_NEAREST);contact.save_png(root+'contact-ne-3x.png')
		return body
	return {'candidate':'rear leg crossover','region':[52,88,30,8],'bootsBelow96':'unchanged'}

