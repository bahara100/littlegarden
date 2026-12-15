var root='C:/nikke-playground/docs/art/pixel/scarlet2-fishing-v2/'
var art='C:/nikke-playground/docs/art/pixel/'
func skin(c:Color)->bool:
	return c.a>0.5 and c.r>c.g+0.078 and c.r>c.b+0.078 and c.r>0.568
func closest(c:Color,values:Array)->Color:
	var best=Color(values[0]);var score=99.0
	for hex in values:
		var p=Color(hex);var value=pow(c.r-p.r,2)+pow(c.g-p.g,2)+pow(c.b-p.b,2)
		if value<score:score=value;best=p
	return best
func make_arm(api,base:Image,d:String,side:String)->Dictionary:
	var selected={};var mask={}
	for y in range(73,85):
		for x in range(54,82):
			if not skin(base.get_pixel(x,y)):continue
			if d=='se' and ((side=='near' and x>=72) or (side=='far' and x<72)):continue
			if d=='ne' and side=='far':continue
			selected[Vector2i(x,y)]=true
	mask=selected.duplicate()
	for p in selected:
		for delta in [Vector2i(-1,-1),Vector2i(0,-1),Vector2i(1,-1),Vector2i(-1,0),Vector2i(1,0),Vector2i(-1,1),Vector2i(0,1),Vector2i(1,1)]:
			var q=p+delta;var c=base.get_pixelv(q)
			if c.a>0.5 and c.to_html(false) in ['39223b','50334c','765263']:mask[q]=true
	var reference=api.create_image(128,128);var dressed=api.create_image(128,128)
	var shift=Vector2i(-5,6) if d=='se' and side=='near' else Vector2i(-2,7) if d=='se' else Vector2i(1,5)
	for p in mask:
		var c=base.get_pixelv(p);var ink:Color
		if selected.has(p):
			ink=closest(c,['#ba7d69','#da9b80','#eeb499','#f5c9ae','#fde1cf','#ffe9da'])
			var guard=(d=='se' and side=='near' and p.y>=79 and p.x<68) or (d=='ne' and p.y>=79 and p.x<75)
			var band=(d=='se' and side=='far' and p.y<=77) or (d=='ne' and p.y<=77)
			if guard:ink=Color('#fffdf9' if c.g>0.85 else '#efeaf4' if c.g>0.78 else '#d9d1e2' if c.g>0.70 else '#beb5ca')
			elif band:ink=Color('#be8ee0' if c.g>0.85 else '#a16acd' if c.g>0.78 else '#8250ac')
		else:ink=closest(c,['#210d28','#352438','#463447'])
		reference.set_pixelv(p+shift,c);dressed.set_pixelv(p+shift,ink)
	return {'reference':reference,'dressed':dressed,'shift':[shift.x,shift.y],'skinPoints':selected.size()}
func run(api,image:Image,project,params:Dictionary):
	var d=str(params.get('dir','se'))
	var master=Image.load_from_file(art+'scarlet2-base-v2/idle-'+d+'.png')
	var base=Image.load_from_file(art+'garden-body-fishing-v3/full-'+d+'.png')
	var core=Image.load_from_file(art+'scarlet2-walk-v4/neutral-'+d+'.png')
	core.blit_rect(master,Rect2i(42,95,42,33),Vector2i(42,95))
	var scabbard=JSON.parse_string(FileAccess.get_file_as_string(art+'scarlet2-walk-v6/front-scabbard-straight.json'))
	if d=='se':
		for col in scabbard.oldColumns+scabbard.columns:
			for y in range(int(col[1]),int(col[2])+1):core.set_pixel(int(col[0]),y,Color(0,0,0,0))
	else:
		for y in range(86,104):
			for x in range(24,49):core.set_pixel(x,y,Color(0,0,0,0))
		var bounds=JSON.parse_string(FileAccess.get_file_as_string(art+'scarlet2-walk-v6/scabbard-line.json')).columns.ne
		for col in bounds:
			for y in range(int(col[1]),int(col[2])+1):core.set_pixel(int(col[0]),y,Color(0,0,0,0))
		# Row95 restoration must not bring back the old hanging right-hand fingertips.
		for y in range(95,99):
			for x in range(80,85):core.set_pixel(x,y,Color(0,0,0,0))
	# Preserve exact approved head/hat and the same planted boots.
	var cap=api.create_image(128,128);cap.blit_rect(master,Rect2i(0,0,128,80),Vector2i.ZERO)
	var near=make_arm(api,base,d,'near');var far=make_arm(api,base,d,'far')
	var sheath=api.create_image(128,128)
	var standing=Image.load_from_file(art+'scarlet2-base-v2/idle-se.png')
	var start_x=63 if d=='se' else 68;var top=87 if d=='se' else 88
	# User requested 2x length: 26 -> 52 columns. Keep the four root and four gold-cap columns.
	# Extend only the white shaft along its axis; preserve each sampled column's thickness.
	for n in range(52):
		var index=n if n<4 else n-26 if n>=48 else 4+int(floor((n-4)*18.0/44.0))
		var col=scabbard.columns[index]
		var sx=int(col[0]);var tx=start_x+n;var ty=top-int(round(n*0.35))
		if n>=48:ty=top-int(round((n-26)*0.35))-9
		for y in range(int(col[1]),int(col[2])+1):
			var c=standing.get_pixel(sx,y)
			if sx<83:
				var row=y-int(col[1]);c=Color('#352438' if row==0 or row==int(col[2])-int(col[1]) else '#fffdf9' if row==1 else '#efeaf4' if row==2 else '#beb5ca')
			if c.a>0.5:sheath.set_pixel(tx,ty+y-int(col[1]),c)
	var full=core.duplicate()
	for part in [sheath,far.dressed,near.dressed,cap]:full.blend_rect(part,Rect2i(0,0,128,128),Vector2i.ZERO)
	for n in ['core','sheath','near','far','cap','full','reference-near','reference-far']:
		var value=core if n=='core' else sheath if n=='sheath' else near.dressed if n=='near' else far.dressed if n=='far' else cap if n=='cap' else full if n=='full' else near.reference if n=='reference-near' else far.reference
		value.save_png(root+n+'-'+d+'.png')
	standing.get_region(Rect2i(77,86,30,18)).save_png(root+'standing-scabbard-close.png')
	sheath.get_region(Rect2i(60,66,62,33)).save_png(root+'held-scabbard-close-'+d+'.png')
	var proof=api.create_image(128,128);proof.fill(Color('#dfe6d4'));proof.blend_rect(full,Rect2i(0,0,128,128),Vector2i.ZERO);proof.resize(768,768,Image.INTERPOLATE_NEAREST);proof.save_png(root+'preview-'+d+'-6x.png')
	return {'direction':d,'nearPoints':near.skinPoints,'farPoints':far.skinPoints,'armShift':{'near':near.shift,'far':far.shift},'sheathColumns':52,'tip':[start_x+51,top-int(round(51*0.35))+2]}
