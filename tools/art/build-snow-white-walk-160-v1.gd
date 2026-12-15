# Native pose dressing of the approved V20 limb silhouettes. No AI leg placement.
# One continuous standing core contains hair/head/neck/collar/torso/hips.
var root='C:/nikke-playground/docs/art/pixel/snow-white-walk-160-v1/'
var base='C:/nikke-playground/docs/art/pixel/garden-body-walk-se-v20/'
var right_legs=[[[45,67],[43,73],[39,80]],[[45,67],[45,74],[44,80]],[[44,67],[47,73],[52,80],[55,86]],[[46,67],[47,74],[48,84]]]
var left_legs=[[[55,67],[58,75],[60,86]],[[55,67],[52,76],[53,85]],[[55,67],[49,72],[43,76],[42,80]],[[56,67],[59,72],[58,77]]]
var right_arms=[[[41,55],[37,60],[34,65]],[[41,55],[37,61],[37,67]],[[41,55],[37,58],[37,61]],[[41,55],[37,61],[36,65]]]
var left_arms=[[[59,55],[60,58],[63,59]],[[59,55],[61,61],[63,64]],[[59,55],[63,61],[65,65]],[[59,55],[61,57],[63,58]]]

func path_info(p:Vector2,points:Array)->Dictionary:
	var total=0.0
	for i in range(points.size()-1):total+=Vector2(points[i+1][0]-points[i][0],points[i+1][1]-points[i][1]).length()
	var best=10000.0
	var along=0.0
	var result={'d':best,'t':0.0,'cross':0.0}
	for i in range(points.size()-1):
		var a=Vector2(points[i][0],points[i][1])
		var b=Vector2(points[i+1][0],points[i+1][1])
		var v=b-a
		var t=clamp((p-a).dot(v)/v.length_squared(),0.0,1.0)
		var q=a+v*t
		var d=p.distance_squared_to(q)
		if d<best:
			best=d
			result={'d':d,'t':(along+v.length()*t)/total,'cross':(p-q).dot(Vector2(v.y,-v.x).normalized())}
		along+=v.length()
	return result

func edge(mask:Image,x:int,y:int)->bool:
	for q in [Vector2i(x-1,y),Vector2i(x+1,y),Vector2i(x,y-1),Vector2i(x,y+1)]:
		if q.x<0 or q.y<0 or q.x>=160 or q.y>=160 or mask.get_pixelv(q).a<0.5:return true
	return false

func arm_masks(original:Image,n:int,api)->Dictionary:
	var result={'right':api.create_image(96,96),'left':api.create_image(96,96)}
	for side in ['right','left']:
		var skin={}
		var bottom=([67,70,64,69] if side=='right' else [61,67,69,61])[n]
		for y in range(55,bottom+1):
			for x in range(28,70):
				if (side=='right' and x>43) or (side=='left' and x<57):continue
				if side=='right' and y>=66 and x>40:continue
				if side=='left' and y>=63 and x<61:continue
				var c=original.get_pixel(x,y)
				if c.a>0.9 and c.r>0.65 and c.r>c.g+0.05 and c.r>c.b+0.06:skin[Vector2i(x,y)]=true
		for y in range(54,bottom+2):
			for x in range(27,71):
				if original.get_pixel(x,y).a<0.9:continue
				var included=false
				for dy in range(-1,2):
					for dx in range(-1,2):
						if skin.has(Vector2i(x+dx,y+dy)):included=true
				var points=right_arms[n] if side=='right' else left_arms[n]
				if y>=55 and y<=points[1][1] and path_info(Vector2(x,y),[points[0],points[1]]).d<=4.0:included=true
				if included:result[side].set_pixel(x,y,Color.WHITE)
	return result

func core_image(api)->Image:
	var im=Image.load_from_file('C:/nikke-playground/docs/art/pixel/snow-white-idle-160-v1/idle-se.png')
	var ranges={90:[66,71],91:[63,70],92:[62,69],93:[62,70],94:[62,70],95:[62,70],96:[62,70],97:[61,70],98:[61,69],99:[60,69],100:[60,68],101:[59,68],102:[59,68],103:[59,68],104:[59,67],105:[58,66],106:[57,66],107:[57,66],108:[56,65],109:[56,65],110:[56,65],111:[56,65],112:[56,64]}
	for y in ranges:
		for x in range(ranges[y][0],ranges[y][1]+1):im.set_pixel(x,y,Color.TRANSPARENT)
	for y in range(98,113):
		var lo=94 if y<101 else 93 if y<105 else 94 if y<109 else 95
		for x in range(lo,103):im.set_pixel(x,y,Color.TRANSPARENT)
	for y in range(113,160):
		for x in range(160):im.set_pixel(x,y,Color.TRANSPARENT)
	# Underpainting behind the old hanging right arm, bounded by the existing hair curtain.
	var hair_rows={90:[65,66],91:[63,66],92:[62,65],93:[62,65],94:[62,64],95:[62,64],96:[62,63],97:[61,63],98:[61,62],99:[60,62],100:[60,61],101:[59,60],102:[59,59]}
	for y in hair_rows:
		for x in range(hair_rows[y][0],hair_rows[y][1]+1):im.set_pixel(x,y,Color('#60596f' if x==hair_rows[y][1] else '#9189b6'))
	return im

func run(api,image:Image,project,params:Dictionary):
	var sheets={}
	for name in ['frame','core','right-leg','left-leg','right-arm','left-arm','ownership']:sheets[name]=api.create_image(640,160)
	var core=core_image(api)
	var standing=Image.load_from_file('C:/nikke-playground/docs/art/pixel/snow-white-idle-160-v1/idle-se.png')
	var proof=api.create_image(320,320)
	for n in range(4):
		var original=Image.load_from_file(base+'frame-'+str(n+1)+'.png')
		var original_arms=arm_masks(original,n,api)
		var layers={}
		for name in ['core','right-leg','left-leg','right-arm','left-arm']:layers[name]=api.create_image(160,160)
		var mask={}
		for name in ['right-leg','left-leg','right-arm','left-arm']:mask[name]=api.create_image(160,160)
		# Inverse sample the approved leg silhouettes; the two root-to-foot paths own the labels.
		for y in range(110,151):
			for x in range(48,112):
				var sx=int(floor((x-15.5)/1.3))
				var sy=int(floor((y-15.5)/1.45))
				if sy<66 or sy>=96 or sx<0 or sx>=96 or original.get_pixel(sx,sy).a<0.9:continue
				# The base's swinging hands share rows66..69 with the pelvis; they are not thigh pixels.
				if sy<70 and (sx<40 or sx>60):continue
				var r=path_info(Vector2(sx,sy),right_legs[n])
				var l=path_info(Vector2(sx,sy),left_legs[n])
				var owner_side='right-leg' if r.d<=l.d else 'left-leg'
				if n==3 and sy>=79:owner_side='right-leg' # The lifted left foot is already above this row.
				mask[owner_side].set_pixel(x,y,Color.WHITE)
		for y in range(86,114):
			for x in range(48,110):
				var sx=int(floor((x-15.5)/1.3))
				var sy=int(floor((y-7.0)/1.5))
				if sy<55 or sy>69 or sx<0 or sx>=96 or original.get_pixel(sx,sy).a<0.9:continue
				if original_arms.right.get_pixel(sx,sy).a>0.9:mask['right-arm'].set_pixel(x,y,Color.WHITE)
				elif original_arms.left.get_pixel(sx,sy).a>0.9:mask['left-arm'].set_pixel(x,y,Color.WHITE)
		var owner=api.create_image(160,160)
		var bandage=api.create_image(160,160)
		for side in ['left','right']:
			for kind in ['leg','arm']:
				var name=side+'-'+kind
				var m=mask[name]
				for y in range(86,151):
					for x in range(48,112):
						if m.get_pixel(x,y).a<0.5:continue
						var sy=(y-15.5)/1.45 if kind=='leg' else (y-7.0)/1.5
						var p=Vector2((x-15.5)/1.3,sy)
						var info=path_info(p,(right_legs[n] if side=='right' else left_legs[n]) if kind=='leg' else (right_arms[n] if side=='right' else left_arms[n]))
						var t=info.t
						var cross=info.cross
						var outline=edge(m,x,y)
						var color=Color('#ffddcb' if cross<0 else '#f1bca6')
						if kind=='leg' and t<0.44:
							if side=='right' and t>=0.10 and t<=0.38:
								color=Color('#bdb4ca' if int(t*120)%9<2 else '#eceef4' if cross<1 else '#d6d9e2')
								if not outline:bandage.set_pixel(x,y,Color.WHITE)
						elif kind=='leg':
							color=Color('#373342' if cross<0 else '#2c2837')
							if abs(cross)<1.2:color=Color('#514b60')
							if t<0.61:color=Color('#c1c5d0' if cross<0 else '#8e929f')
							if t>=0.61 and t<0.65:color=Color('#211c2b')
							if t>0.85:color=Color('#60596f' if cross<0 else '#433f50')
							if t>0.90 and t<0.94:color=Color('#8a829b' if cross<0 else '#514b60')
							if t>0.96:color=Color('#211c2b')
							# Transfer the standing boot's actual material pixels as texture only.
							# Pose/alpha still comes exclusively from the approved base, never a rotated boot stamp.
							var tx=(73 if side=='right' else 89)+int(round(cross*1.15))
							var ty=124+int(floor(clamp((t-0.44)/0.56,0.0,1.0)*19))
							if tx>=0 and tx<160:
								var material=standing.get_pixel(tx,ty)
								if material.a>0.9 and not(material.r>material.g+0.06 and material.r>material.b+0.06):color=material
						else:
							color=Color('#433f50' if cross<0 else '#2c2837')
							if abs(cross)<1.2:color=Color('#60596f')
							if (t>0.22 and t<0.29) or (t>0.50 and t<0.57):color=Color('#211c2b')
							if t>0.37 and t<0.43:color=Color('#8a829b')
							if t>0.76 and int(abs(cross)*1.5)%3==0:color=Color('#211c2b')
							var tx=int(round(69-10*t+cross*1.1)) if side=='right' else int(round(95+2*t+cross))
							var ty=int(round(92+24*t)) if side=='right' else int(round(98+18*t))
							if tx>=0 and tx<160 and ty<160:
								var material=standing.get_pixel(tx,ty)
								if material.a>0.9 and material.r<0.55 and material.g<0.55:color=material
						if outline:color=Color('#211c2b')
						layers[name].set_pixel(x,y,color)
						owner.set_pixel(x,y,Color('#e65c74' if side=='right' else '#429fc7'))
		var bob=-1 if n%2==1 else 0
		layers.core.blit_rect(core,Rect2i(0,0,160,160),Vector2i(0,bob))
		var full=api.create_image(160,160)
		for name in ['left-arm','left-leg','right-leg','core','right-arm']:
			full.blend_rect(layers[name],Rect2i(0,0,160,160),Vector2i.ZERO)
			layers[name].save_png(root+name+'-se-'+str(n+1)+'.png')
		var overlay=full.duplicate()
		for y in range(160):
			for x in range(160):
				if owner.get_pixel(x,y).a>0.5:
					# Only visible limb pixels get colored; the opaque torso stays in front.
					var c=full.get_pixel(x,y)
					var is_arm=layers['right-arm'].get_pixel(x,y).a>0.9
					if is_arm or layers.core.get_pixel(x,y).a<0.5:overlay.set_pixel(x,y,owner.get_pixel(x,y))
		full.save_png(root+'frame-se-'+str(n+1)+'.png')
		bandage.save_png(root+'bandage-mask-se-'+str(n+1)+'.png')
		overlay.save_png(root+'ownership-se-'+str(n+1)+'.png')
		for name in layers:sheets[name].blit_rect(layers[name],Rect2i(0,0,160,160),Vector2i(n*160,0))
		sheets.frame.blit_rect(full,Rect2i(0,0,160,160),Vector2i(n*160,0))
		sheets.ownership.blit_rect(overlay,Rect2i(0,0,160,160),Vector2i(n*160,0))
		proof.blit_rect(full,Rect2i(0,0,160,160),Vector2i(n%2*160,n/2*160))
	for name in sheets:sheets[name].save_png(root+name+'-sheet-se.png')
	proof.resize(960,960,Image.INTERPOLATE_NEAREST)
	proof.save_png(root+'contact-se-3x.png')
	return {'frames':4,'method':'approved base alpha for each labeled limb; continuous head-to-hip standing core','bob':[0,-1,0,-1]}
