# Pixelorama eval_gdscript, SE V2 frame index 1, body layer index 1.
# params.art ends with /docs/art/pixel/. Without export, write only a preview.
func run(api, image: Image, project, params: Dictionary):
	var art = str(params.art)
	var out = art+"snow-white-walk-96-v2/"
	var rules = JSON.parse_string(FileAccess.get_file_as_string(art+"snow-white-idle-96-v2/source/recipe.json"))
	var palette = JSON.parse_string(FileAccess.get_file_as_string(art+"snow-white-idle-v1/palette.json"))
	var fix = rules.walk_se2_legs
	if project.name!="snow-white-walk-96-se-v2" or project.frames.size()!=4: return "Wrong project"
	if project.layers[0].visible or not project.layers[0].locked: return "Unlocked base"
	var cels = project.frames[1].cels
	var guide = cels[0].get_image()
	var head = cels[2].get_image()
	var body = cels[1].get_image().duplicate()
	if image.get_data()!=body.get_data(): return "Select SE2 body"
	var base = Image.load_from_file(art+fix.guide)
	base.convert(Image.FORMAT_RGBA8)
	if guide.get_region(Rect2i(16,24,96,96)).get_data()!=base.get_data(): return "Wrong guide"
	var inks = {".":Color(0,0,0,0)}
	for i in range(palette.size()): inks[rules.codes[i]]=Color.from_string(palette[i],Color.TRANSPARENT)
	for row in fix.rows:
		if row[2].length()!=row[3].length(): return "Invalid run"
		for j in range(row[2].length()):
			var pos = Vector2i(int(row[0])+j,int(row[1]))
			if not Rect2i(57,94,19,20).has_point(pos) or head.get_pixelv(pos).a!=0: return "Bounds"
			if body.get_pixelv(pos).to_rgba32()!=inks[row[2][j]].to_rgba32(): return "Source "+str(pos)
			var color = inks[row[3][j]]
			if color.a!=guide.get_pixelv(pos).a: return "Contour "+str(pos)
			body.set_pixelv(pos,color)
	var full = body.duplicate()
	full.blit_rect_mask(head,head,Rect2i(0,0,128,128),Vector2i.ZERO)
	if not params.get("export",false):
		return full.save_png(params.preview)
	var se = Image.load_from_file(out+"walk-se.png")
	var sw = Image.load_from_file(out+"walk-sw.png")
	se.blit_rect(full,Rect2i(0,0,128,128),Vector2i(128,0))
	if full.save_png(out+"walk-se-2.png")!=OK: return "SE"
	full.flip_x()
	sw.blit_rect(full,Rect2i(0,0,128,128),Vector2i(128,0))
	if full.save_png(out+"walk-sw-2.png")!=OK: return "SW"
	if se.save_png(out+"walk-se.png")!=OK or sw.save_png(out+"walk-sw.png")!=OK: return "Sheets"
	if body.save_png(out+"layers/body-walk-se-2.png")!=OK: return "Body"
	return body
