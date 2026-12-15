var root='C:/nikke-playground/docs/art/pixel/garden-body-fishing-v2/'
var ink=Color('#39223b')
var skin=Color('#ffddbf')
var shade=Color('#f6c4aa')
func poly(im:Image,points:Array,c:Color):
	var p=PackedVector2Array()
	for v in points:p.append(Vector2(v[0],v[1]))
	for y in range(96):
		for x in range(96):
			if Geometry2D.is_point_in_polygon(Vector2(x+0.5,y+0.5),p):im.set_pixel(x,y,c)
func outlined(im:Image,points:Array,c:Color):
	var mask=Image.create(96,96,false,Image.FORMAT_RGBA8)
	poly(mask,points,c)
	for y in range(1,95):
		for x in range(1,95):
			if mask.get_pixel(x,y).a==0:continue
			var edge=false
			for delta in [Vector2i(-1,0),Vector2i(1,0),Vector2i(0,-1),Vector2i(0,1)]:
				if mask.get_pixel(x+delta.x,y+delta.y).a==0:edge=true
			im.set_pixel(x,y,ink if edge else c)
func run(api,image:Image,project,params:Dictionary):
	var d=str(params.get('dir','ne'))
	var front=Image.load_from_file('C:/nikke-playground/docs/art/pixel/garden-body-base-v2/base-idle-se.png')
	var rear=Image.load_from_file('C:/nikke-playground/docs/art/pixel/garden-friends-base-walk-v2/base-idle-ne.png')
	var original=front if d=='se' else rear
	var core=api.create_image(96,96)
	# One continuous approved pelvis / planted legs. No generated horizontal torso splice.
	core.blit_rect(original,Rect2i(0,75,96,21),Vector2i(0,75))
	# Neck is centered over the same pelvis, not the old rear head's left-hand attachment.
	outlined(core,[[46,50],[55,50],[55,55],[59,57],[57,61],[45,60],[43,56],[46,54]],skin)
	poly(core,[[46,51],[53,51],[53,54],[49,56],[46,55]],shade)
	# Continuous shoulder -> waist -> shorts contour, shared proportions front / rear.
	outlined(core,[[44,54],[47,55],[52,56],[55,54],[59,55],[62,60],[60,62],[58,61],[58,65],[60,69],[61,73],[59,76],[52,76],[50,74],[48,76],[41,75],[40,72],[42,68],[43,64],[43,61],[40,61],[40,57]],Color('#c1bdc9'))
	poly(core,[[42,57],[45,58],[45,64],[44,69],[43,73],[48,74],[42,74],[41,72],[43,67]],Color('#9994a5'))
	poly(core,[[57,59],[60,59],[59,62],[57,62],[57,67],[59,70],[60,73],[57,74],[55,70]],Color('#9994a5'))
	poly(core,[[45,55],[48,56],[52,57],[55,55],[56,57],[53,59],[48,59],[44,57]],Color('#777188'))
	poly(core,[[46,55],[49,56],[52,56],[54,55],[53,57],[49,58],[46,57]],skin if d=='se' else Color('#9994a5'))
	# Shorts seam is an actual single-pixel contour; legs retain their original back/front shoes.
	for p in [[50,71],[50,72],[50,73],[49,74]]:core.set_pixel(p[0],p[1],Color('#777188'))
	var far=api.create_image(96,96);var near=api.create_image(96,96)
	if d=='se':
		outlined(far,[[56,58],[61,57],[63,61],[66,58],[69,59],[68,64],[63,67],[60,66],[57,63]],skin)
		poly(far,[[58,60],[60,60],[63,64],[66,62],[66,65],[62,66]],shade)
		outlined(near,[[41,59],[47,60],[46,65],[49,67],[55,65],[59,67],[59,71],[55,74],[51,73],[44,72],[40,68],[40,63]],skin)
		poly(near,[[41,62],[43,62],[43,67],[46,70],[51,71],[55,71],[55,73],[46,72],[41,69]],shade)
	else:
		# Rear 3/4: far shoulder is hidden on the forward/right side, not at the left silhouette.
		# One connected forearm and upper grip. The near arm has its own lower grip.
		outlined(far,[[56,56],[62,56],[68,54],[71,51],[74,50],[77,52],[78,55],[76,58],[73,59],[70,58],[66,60],[60,62],[56,60]],skin)
		poly(far,[[61,59],[66,58],[70,56],[73,56],[76,54],[76,56],[74,58],[71,57],[67,59],[61,61]],shade)
		# Hide the upper arm behind the existing torso; no stray skin remains at the left sleeve.
		for y in range(52,75):
			for x in range(0,61):
				if core.get_pixel(x,y).a>0:far.set_pixel(x,y,Color(0,0,0,0))
		outlined(near,[[56,59],[62,59],[62,64],[65,63],[66,62],[69,62],[71,65],[70,68],[67,70],[62,72],[58,71],[55,69],[54,65],[54,61]],skin)
		poly(near,[[55,62],[57,62],[57,66],[59,68],[62,69],[67,67],[69,65],[70,66],[68,69],[62,71],[58,70],[55,67]],shade)
	var pole=api.create_image(96,96)
	# Integer-stepped, fixed 3px shaft (one dark edge either side).
	for y in range(35 if d=='ne' else 31,74):
		var x=(91-int(round((y-35)*0.84))) if d=='ne' else (89-int(round((y-31)*0.84)))
		pole.set_pixel(x-1,y,ink);pole.set_pixel(x,y,Color('#9994a5'));pole.set_pixel(x+1,y,ink)
	# Visible fingers cover the shaft; no detached second hand pasted at an elbow.
	var grips=api.create_image(96,96)
	outlined(grips,[[63,57],[67,56],[70,59],[69,62],[66,63],[62,61]],skin)
	poly(grips,[[65,60],[69,59],[69,61],[66,62]],shade)
	outlined(grips,[[55,65],[58,64],[62,67],[61,70],[57,72],[54,70]],skin)
	poly(grips,[[56,69],[60,67],[61,68],[59,71],[57,71]],shade)
	if d=='se':near.blend_rect(grips,Rect2i(0,0,96,96),Vector2i.ZERO)
	var head=api.create_image(96,96)
	# Both directions use the clean round approved cranium at native resolution, without scaling.
	head.blit_rect(front,Rect2i(0,0,96,52),Vector2i.ZERO)
	var full=api.create_image(96,96)
	for part in ([core,pole,far,near,head] if d=='ne' else [far,core,pole,near,head]):full.blend_rect(part,Rect2i(0,0,96,96),Vector2i.ZERO)
	var names=['far','core','pole','near','head','full']
	var values=[far,core,pole,near,head,full]
	for n in range(names.size()):values[n].save_png(root+names[n]+'-'+d+'.png')
	var preview=api.create_image(96,96);preview.fill(Color('#dfe6d4'));preview.blend_rect(full,Rect2i(0,0,96,96),Vector2i.ZERO);preview.resize(576,576,Image.INTERPOLATE_NEAREST);preview.save_png(root+'preview-'+d+'-6x.png')
	return {'direction':d,'armWidth':'5px skin with 1px border, bent joints hand-contoured','rearHead':'approved round front base, native 1:1','body':'continuous neck/torso/pelvis, no generated row splice'}
