# Snow White sit/walk on the 96px body: builds snow-white-sit-96-{se,ne}-v1.pxo (1 frame) and
# snow-white-walk-96-{se,ne}-v1.pxo (4 frames, 6 FPS), 3 layers each (hidden base reference, body, head).
# Run with the Pixelorama MCP eval_gdscript on an empty 128x128 tab, params:
#   stage = folder written by pack_motion.py prepare (ends with /)
#   art   = docs/art/pixel/ (ends with /)
func run(api,image:Image,project,params:Dictionary):
	if image.get_used_rect().has_area(): return "Use an empty build tab"
	var stage=str(params.stage)
	var art=str(params.art)
	var raw=api.raw_api
	var saves=raw.import.open_save_autoload()
	var frame_script=load("res://src/Classes/Frame.gd")
	var results={}
	for kind in ["sit","walk"]:
		var names=JSON.parse_string(FileAccess.get_file_as_string(stage+kind+"-layers.json"))
		var count=1 if kind=="sit" else 4
		for d in ["se","ne"]:
			var frames=Array([],TYPE_OBJECT,"RefCounted",frame_script)
			var work=raw.project.new_project(frames,"snow-white-"+kind+"-96-"+d,Vector2(128,128),Color.TRANSPARENT)
			raw.project.current_project=work
			while work.frames.size()<count:
				raw.project.add_new_frame(work.frames.size()-1)
			while work.layers.size()<names.size():
				raw.project.add_new_layer(work.layers.size()-1,names[work.layers.size()],0)
			for i in range(names.size()):
				work.layers[i].index=i
				work.layers[i].name=names[i]
			work.order_layers()
			work.fps=6
			for n in range(count):
				for i in range(names.size()):
					var file="%s-%s-%d-%d.png"%[kind,d,n+1,i+1]
					var pic=Image.load_from_file(stage+file)
					if pic==null: return "Missing "+file
					pic.convert(Image.FORMAT_RGBA8)
					var cel=work.frames[n].cels[i]
					cel.get_image().blit_rect(pic,Rect2i(0,0,128,128),Vector2i.ZERO)
					cel.update_texture()
			work.layers[0].visible=false
			work.layers[0].locked=true
			work.current_frame=0
			work.save_path=art+"snow-white-"+kind+"-96-v1/snow-white-"+kind+"-96-"+d+"-v1.pxo"
			saves.save_pxo_file(work.save_path,false)
			if not FileAccess.file_exists(work.save_path): return "Save failed "+kind+d
			results[kind+"-"+d]=FileAccess.get_file_as_bytes(work.save_path).size()
	raw.project.current_project=project
	return results
