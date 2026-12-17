# Execute as PixMcpBridge eval_gdscript on a fresh, empty 128×128 "walk128-R2-build" tab.
# Never draw on an existing project. Saves the eight new files in this candidate folder only.
func run(api,image:Image,project,params:Dictionary):
	if project.name!="walk128-R2-build" or not image.is_empty() and image.get_used_rect().has_area():
		return "Use an empty build tab"
	var path="C:/nikke-playground/docs/art/pixel/garden-body-walk-128-v1/"
	var art=GDScript.new()
	art.source_code=FileAccess.get_file_as_string(path+"source/draw.gd")
	if art.reload()!=OK: return "Compile error in draw.gd"
	var painter=art.new()
	var raw=api.raw_api
	var saves=raw.import.open_save_autoload()
	var frame_script=load("res://src/Classes/Frame.gd")
	var results={}
	for kind in ["base","test"]:
		for d in ["se","ne","sw","nw"]:
			var title=kind+"-"+d
			if not title in params.get("files",[title]): continue
			var frames=Array([],TYPE_OBJECT,"RefCounted",frame_script)
			var work=raw.project.new_project(frames,"walk128-R2-"+title,Vector2(128,128),Color.TRANSPARENT)
			raw.project.current_project=work
			var result=painter.run(api,work.frames[0].cels[0].get_image(),work,{})
			if not result is Dictionary: return [title,result]
			work.save_path=path+title+".pxo"
			if work.export_profile is Dictionary:
				work.export_profile["directory_path"]=path.trim_suffix("/")
				work.export_profile["file_name"]=title
			saves.save_pxo_file(work.save_path,false)
			if not FileAccess.file_exists(work.save_path): return "Save failed "+title
			results[title]=FileAccess.get_file_as_bytes(work.save_path).size()
	raw.project.current_project=project
	return results
