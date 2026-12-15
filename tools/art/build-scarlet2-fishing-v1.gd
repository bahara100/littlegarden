var root='C:/nikke-playground/docs/art/pixel/scarlet2-fishing-v1/'
var source_root='C:/nikke-playground/docs/art/pixel/scarlet2-base-v2/'
var ink=Color('#352438')
func poly(api,points:Array,fill:Color)->Image:
	var result=api.create_image(128,128)
	var mask={};var polygon=PackedVector2Array()
	for p in points:polygon.append(Vector2(p[0],p[1]))
	for y in range(77,98):
		for x in range(44,94):
			if Geometry2D.is_point_in_polygon(Vector2(x+0.5,y+0.5),polygon):mask[Vector2i(x,y)]=true
	for p in mask:
		for delta in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
			if not mask.has(p+delta):result.set_pixelv(p+delta,ink)
	for p in mask:result.set_pixelv(p,fill)
	return result
func run(api,image:Image,project,params:Dictionary):
	var d=str(params.get('dir','se'))
	var master=Image.load_from_file(source_root+'idle-'+d+'.png')
	var core=Image.load_from_file('C:/nikke-playground/docs/art/pixel/scarlet2-walk-v4/neutral-'+d+'.png')
	# Rejoin the exact approved standing legs; remove only the old waist scabbard tail.
	core.blit_rect(master,Rect2i(42,95,42,33),Vector2i(42,95))
	if d=='se':
		for y in range(90,106):
			for x in range(83,108):core.set_pixel(x,y,Color.TRANSPARENT)
	else:
		for y in range(86,103):
			for x in range(24,53):core.set_pixel(x,y,Color.TRANSPARENT)
	var far=poly(api,[[70,79],[74,79],[78,84],[85,84],[87,87],[85,90],[77,89],[74,86],[72,84]],Color('#f5c9ae'))
	var near=poly(api,[[53,79],[57,81],[56,86],[61,87],[70,86],[74,87],[74,90],[70,92],[59,92],[52,90],[50,88],[51,84]],Color('#f5c9ae'))
	if d=='ne':
		far=poly(api,[[57,79],[61,79],[63,85],[68,87],[78,86],[82,88],[81,91],[66,92],[60,89],[57,85]],Color('#f5c9ae'))
		near=poly(api,[[71,79],[75,79],[79,85],[85,84],[89,86],[88,90],[83,91],[76,89],[72,85]],Color('#f5c9ae'))
	var armor=poly(api,[[55,86],[62,87],[62,91],[57,91],[53,89]],Color('#efeaf4')) if d=='se' else poly(api,[[77,85],[83,85],[84,89],[79,89]],Color('#efeaf4'))
	near.blend_rect(armor,Rect2i(0,0,128,128),Vector2i.ZERO)
	# Original standing fingers, integer translation only, keep the small SD hand detail.
	var hand_rect=Rect2i(46,90,6,5) if d=='se' else Rect2i(78,91,6,5)
	var hand_at=Vector2i(71,87) if d=='se' else Vector2i(84,85)
	for y in range(hand_rect.size.y):
		for x in range(hand_rect.size.x):
			var c=master.get_pixelv(hand_rect.position+Vector2i(x,y))
			if c.a>0.9 and c.r>c.g+0.05 and c.r>c.b+0.05:near.set_pixelv(hand_at+Vector2i(x,y),c)
	var rod=api.create_image(128,128)
	var start=68 if d=='se' else 75
	var end=112 if d=='se' else 116
	for x in range(start,end+1):
		var y=94-int(round((x-start)*0.5))
		for dy in range(-2,3):
			var c=ink if abs(dy)==2 else Color('#fffdf9') if dy==-1 else Color('#efeaf4') if dy==0 else Color('#beb5ca')
			if x>=end-2 and abs(dy)<2:c=Color('#c49c55')
			rod.set_pixel(x,y+dy,c)
	# A band on the exposed upper arm and fine shadows retain the original outfit materials.
	for y in range(81,84):
		for x in range(72,76):
			if far.get_pixel(x,y).a>0.9:far.set_pixel(x,y,Color('#8250ac' if x>73 else '#a16acd'))
	for arm in [far,near]:
		var original=arm.duplicate()
		for y in range(80,95):
			for x in range(46,91):
				if original.get_pixel(x,y).to_html(false)!='f5c9ae':continue
				if original.get_pixel(x,y+1).a<0.5:arm.set_pixel(x,y,Color('#da9b80'))
				elif original.get_pixel(x,y-1).a<0.5:arm.set_pixel(x,y,Color('#fde1cf'))
	var grip=api.create_image(128,128)
	var full=far.duplicate()
	full.blend_rect(core,Rect2i(0,0,128,128),Vector2i.ZERO)
	full.blend_rect(rod,Rect2i(0,0,128,128),Vector2i.ZERO)
	full.blend_rect(near,Rect2i(0,0,128,128),Vector2i.ZERO)
	# Far hand remains in front of the held scabbard.
	for y in range(84,90):
		for x in range(81,87):
			var c=far.get_pixel(x,y)
			if c.a>0.9:full.set_pixel(x,y,c);grip.set_pixel(x,y,c)
	for part in ['core','far','rod','near','grip','full']:
		var value=core if part=='core' else far if part=='far' else rod if part=='rod' else near if part=='near' else grip if part=='grip' else full
		value.save_png(root+part+'-'+d+'.png')
	var proof=full.duplicate();proof.resize(512,512,Image.INTERPOLATE_NEAREST);proof.save_png(root+'preview-'+d+'-4x.png')
	return {'direction':d,'tip':[end,94-int(round((end-start)*0.5))],'head':'approved standing native pixels'}
