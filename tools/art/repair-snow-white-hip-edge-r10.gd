var root='C:/nikke-playground/docs/art/pixel/snow-white-walk-v1/'
func repair(body:Image):
	# Screenshot registered at 2x, offset (77,147). Only the two circled hip edges.
	var left=[[55,88],[56,88],[57,89],[58,89],[59,90],[60,90],[61,91],[62,91]]
	var outline=[[76,87],[76,88],[75,89],[75,90]]
	var trim=[[77,87],[77,88],[77,89],[76,89],[76,90]]
	for p in left+outline:body.set_pixel(p[0],p[1],Color('#1c1927'))
	for p in trim:body.set_pixel(p[0],p[1],Color(0,0,0,0))

func run(api,image:Image,project,params:Dictionary):
	var body=Image.load_from_file(root+'before-hip-edge-r10/body-ne-3.png');repair(body)
	var full=body.duplicate();full.blend_rect(Image.load_from_file(root+'head-ne-3.png'),Rect2i(0,0,128,128),Vector2i.ZERO)
	var proof=api.create_image(72,26);proof.fill(Color('#dfe6d4'))
	proof.blend_rect(Image.load_from_file(root+'before-hip-edge-r10/frame-ne-3.png'),Rect2i(50,79,36,26),Vector2i.ZERO)
	proof.blend_rect(full,Rect2i(50,79,36,26),Vector2i(36,0));proof.resize(864,312,Image.INTERPOLATE_NEAREST);proof.save_png(root+'hip-edge-r10-before-after.png')
	if params.get('commit',false):
		body.save_png(root+'body-ne-3.png');full.save_png(root+'frame-ne-3.png')
		var mirror=full.duplicate();mirror.flip_x();mirror.save_png(root+'frame-nw-3.png')
		for part in ['body','frame']:
			var sheet=Image.load_from_file(root+part+'-sheet-ne.png');sheet.blit_rect(body if part=='body' else full,Rect2i(0,0,128,128),Vector2i(256,0));sheet.save_png(root+part+'-sheet-ne.png')
		var contact=api.create_image(256,256)
		for i in range(4):contact.blit_rect(Image.load_from_file(root+'frame-ne-'+str(i+1)+'.png'),Rect2i(0,0,128,128),Vector2i(i%2*128,i/2*128))
		contact.resize(768,768,Image.INTERPOLATE_NEAREST);contact.save_png(root+'contact-ne-3x.png')
		return body
	return {'leftOutline':8,'rightTrim':5,'rightOutline':4,'scope':'two circled hip edges only'}
