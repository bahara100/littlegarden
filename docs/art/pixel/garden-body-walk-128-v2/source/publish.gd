# 128px walk base V2, step 4. Run as PixMcpBridge eval_gdscript on a fresh empty 128x128 tab,
# params {"stage": "<folder from pack.py prepare>/", "out": "C:/nikke-playground/docs/art/pixel/garden-body-walk-128-v2/"}.
# Builds base-{dir}.pxo (locked base + hidden plain enlargement) and test-{dir}.pxo (the fixed
# 8-layer stack, base locked) from the staged PNGs. 4 frames, 6 FPS. Draws nothing new.
func setup(api,project,names):
	var raw=api.raw_api
	while project.frames.size()<4:
		raw.project.add_new_frame(project.frames.size()-1)
	while project.layers.size()<names.size():
		raw.project.add_new_layer(project.layers.size()-1,names[project.layers.size()],0)
	for i in range(names.size()):
		project.layers[i].index=i
		project.layers[i].name=names[i]
		project.layers[i].locked=false
		project.layers[i].visible=true
	project.order_layers()
	project.fps=6

func run(api,image:Image,project,params:Dictionary):
	if image.get_used_rect().has_area(): return "Use an empty build tab"
	var stage=str(params.stage)
	var out=str(params.out)
	var raw=api.raw_api
	var saves=raw.import.open_save_autoload()
	var frame_script=load("res://src/Classes/Frame.gd")
	var test_names=JSON.parse_string(FileAccess.get_file_as_string(stage+"layers.json"))
	var results={}
	for kind in ["base","test"]:
		for d in ["se","ne","sw","nw"]:
			var names=["베이스","참고 · 96px 단순 확대 (숨김)"] if kind=="base" else test_names
			var frames=Array([],TYPE_OBJECT,"RefCounted",frame_script)
			var work=raw.project.new_project(frames,"walk128-v2-"+kind+"-"+d,Vector2(128,128),Color.TRANSPARENT)
			raw.project.current_project=work
			setup(api,work,names)
			for n in range(4):
				for i in range(names.size()):
					var file=("base-%s-%d-%d.png" if kind=="base" else "%s-%d-%d.png")%[d,n+1,i+1]
					var pic=Image.load_from_file(stage+file)
					if pic==null: return "Missing "+file
					pic.convert(Image.FORMAT_RGBA8)
					var cel=work.frames[n].cels[i]
					cel.get_image().blit_rect(pic,Rect2i(0,0,128,128),Vector2i.ZERO)
					cel.update_texture()
			if kind=="base":
				work.layers[1].visible=false
				work.layers[1].locked=true
			work.layers[0].locked=true
			work.current_frame=0
			work.save_path=out+kind+"-"+d+".pxo"
			saves.save_pxo_file(work.save_path,false)
			if not FileAccess.file_exists(work.save_path): return "Save failed "+kind+"-"+d
			results[kind+"-"+d]=FileAccess.get_file_as_bytes(work.save_path).size()
	raw.project.current_project=project
	return results
