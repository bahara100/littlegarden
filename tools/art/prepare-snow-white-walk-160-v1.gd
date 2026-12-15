# The approved SE V20 pixels are not reposed. Recoloring is a review guide only.
var root='C:/nikke-playground/docs/art/pixel/snow-white-walk-160-v1/'
var base='C:/nikke-playground/docs/art/pixel/garden-body-walk-se-v20/'
var right_legs=[[[45,67],[43,73],[39,80]],[[45,67],[45,74],[44,80]],[[44,67],[47,73],[52,80],[55,86]],[[46,67],[47,74],[48,84]]]
var left_legs=[[[55,67],[58,75],[60,86]],[[55,67],[52,76],[53,85]],[[55,67],[49,72],[43,76],[42,80]],[[56,67],[59,72],[58,77]]]

func distance_to_path(p:Vector2,points:Array)->float:
	var result=10000.0
	for i in range(points.size()-1):
		var a=Vector2(points[i][0],points[i][1])
		var b=Vector2(points[i+1][0],points[i+1][1])
		var t=clamp((p-a).dot(b-a)/(b-a).length_squared(),0.0,1.0)
		result=min(result,p.distance_squared_to(a+(b-a)*t))
	return result

func run(api,image:Image,project,params:Dictionary):
	var script=GDScript.new()
	script.source_code=FileAccess.get_file_as_string('C:/nikke-playground/tools/art/build-snow-white-walk-160-v1.gd')
	script.reload()
	var builder=script.new()
	var sheet=api.create_image(320,320)
	var color_sheet=api.create_image(320,320)
	for n in range(4):
		var original=Image.load_from_file(base+'frame-'+str(n+1)+'.png')
		var colored=original.duplicate()
		var arms=builder.arm_masks(original,n,api)
		for y in range(96):
			for x in range(96):
				var c=original.get_pixel(x,y)
				if c.a<0.9:continue
				var side=''
				if arms.right.get_pixel(x,y).a>0.9:side='right'
				elif arms.left.get_pixel(x,y).a>0.9:side='left'
				elif y>=68 and (y>=70 or (x>=40 and x<=60)):
					side='right' if distance_to_path(Vector2(x,y),right_legs[n])<=distance_to_path(Vector2(x,y),left_legs[n]) else 'left'
					if n==3 and y>=79:side='right' # The raised left foot ends above this row.
				if side!='':
					var light=(c.r+c.g+c.b)/3.0
					var tint=Color('#e65c74') if side=='right' else Color('#429fc7')
					colored.set_pixel(x,y,tint*Color(light,light,light,1.0))
		original.resize(128,128,Image.INTERPOLATE_NEAREST)
		colored.resize(128,128,Image.INTERPOLATE_NEAREST)
		var full=api.create_image(160,160)
		var guide=api.create_image(160,160)
		full.blit_rect(original,Rect2i(0,0,128,128),Vector2i(16,26))
		guide.blit_rect(colored,Rect2i(0,0,128,128),Vector2i(16,26))
		full.save_png(root+'base-se-'+str(n+1)+'.png')
		guide.save_png(root+'guide-se-'+str(n+1)+'.png')
		sheet.blit_rect(full,Rect2i(0,0,160,160),Vector2i(n%2*160,n/2*160))
		color_sheet.blit_rect(guide,Rect2i(0,0,160,160),Vector2i(n%2*160,n/2*160))
	sheet.resize(960,960,Image.INTERPOLATE_NEAREST)
	color_sheet.resize(960,960,Image.INTERPOLATE_NEAREST)
	sheet.save_png(root+'base-contact-3x.png')
	color_sheet.save_png(root+'guide-contact-3x.png')
	return {'frames':4,'right':'pink','left':'blue','base':'SE V20 unchanged geometry; recoloring marks limb ownership'}
