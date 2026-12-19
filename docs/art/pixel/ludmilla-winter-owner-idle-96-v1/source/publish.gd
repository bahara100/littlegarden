# Ludmilla: Winter Owner idle on the 96px body, V1: builds ludmilla-winter-owner-idle-96-{se,ne}-v1.pxo (one frame, 3 layers).
# Run with the Pixelorama MCP eval_gdscript on an empty 128x128 tab, params:
#   stage = folder written by pack.py prepare (ends with /)
#   out   = this folder (ends with /)
#   dirs  = optional, e.g. ["se"] to rebuild only the front (default both)
func run(api,image:Image,project,params:Dictionary):
	if image.get_used_rect().has_area(): return "Use an empty build tab"
	var stage=str(params.stage)
	var out=str(params.out)
	var raw=api.raw_api
	var saves=raw.import.open_save_autoload()
	var frame_script=load("res://src/Classes/Frame.gd")
	var names=JSON.parse_string(FileAccess.get_file_as_string(stage+"layers.json"))
	var results={}
	var dirs=params.get("dirs",["se","ne"])
	for d in dirs:
		var frames=Array([],TYPE_OBJECT,"RefCounted",frame_script)
		var work=raw.project.new_project(frames,"ludmilla-winter-owner-idle-96-"+d,Vector2(128,128),Color.TRANSPARENT)
		raw.project.current_project=work
		while work.layers.size()<names.size():
			raw.project.add_new_layer(work.layers.size()-1,names[work.layers.size()],0)
		for i in range(names.size()):
			work.layers[i].index=i
			work.layers[i].name=names[i]
		work.order_layers()
		for i in range(names.size()):
			var pic=Image.load_from_file(stage+"%s-%d.png"%[d,i+1])
			if pic==null: return "Missing layer "+d+str(i+1)
			pic.convert(Image.FORMAT_RGBA8)
			var cel=work.frames[0].cels[i]
			cel.get_image().blit_rect(pic,Rect2i(0,0,128,128),Vector2i.ZERO)
			cel.update_texture()
		work.layers[0].visible=false
		work.layers[0].locked=true
		work.save_path=out+"ludmilla-winter-owner-idle-96-"+d+"-v1.pxo"
		saves.save_pxo_file(work.save_path,false)
		if not FileAccess.file_exists(work.save_path): return "Save failed "+d
		results[d]=FileAccess.get_file_as_bytes(work.save_path).size()
	raw.project.current_project=project
	return results
