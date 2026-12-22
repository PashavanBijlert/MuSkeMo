import bpy

from bpy.types import (Panel,
                        Operator)


from .. import VIEW3D_PT_MuSkeMo  #the class in which all panels will be placed

class CreateLandmarkOperator(Operator):
    bl_idname = "landmark.create_landmark"
    bl_label = "Creates a landmark at the 3D cursor location"  #not sure what bl_label does, bl_description gives a hover tooltip
    bl_description = "Creates a landmark at the 3D cursor location"
    bl_options = {"UNDO"} #enables undoing
    def execute(self, context):

        muskemo = bpy.context.scene.muskemo

        landmark_name = muskemo.landmark_name
        landmark_radius = muskemo.landmark_radius #in meters

        colname = muskemo.landmark_collection #name for the collection that will contain the landmarks

        active_obj = bpy.context.active_object  #should be the body that you want to parent the point to
        sel_obj = bpy.context.selected_objects  #should be the body that you want to parent the point to

        sel_obj_backup = sel_obj.copy() #store this to restore the selected object state after the operator is finished
         #Ensure unique name
        if landmark_name in bpy.data.objects:
            self.report({'ERROR'}, "An object with the name '" + landmark_name + "' already exists in the scene. Choose a unique (unused) name for the new LANDMARK. Operation cancelled.")
            return {'FINISHED'}
        
        if not landmark_name:
            self.report({'ERROR'}, "You didn't input a LANDMARK name. Choose a unique (unused) name for the new LANDMARK. Operation cancelled.")
            return {'FINISHED'}

        if len(sel_obj)<1:
            self.report({'ERROR'}, "Landmarks must be parented to a Mesh or a BODY, select one that you would like to parent the landmark to. Operation cancelled")
            return {'FINISHED'}

        if len(sel_obj)>1:
            self.report({'ERROR'}, "Landmarks must be parented to a single mesh or BODY, select one you would like to parent the landmark to. Operation cancelled")
            return {'FINISHED'}
        
        target_obj = sel_obj[0]

        create_parent_body = False #if we encounter a mesh without a parent body, this becomes true and we create one
        attachment_message = ""

        if target_obj.get('MuSkeMo_type'): #if it has a MuSkeMo_type, and thus was created by MuSkeMo 

            if target_obj['MuSkeMo_type'] not in ('BODY', 'GEOMETRY', 'GEOM_PRIMITIVE'): #if it's not a BODY or a GEOMETRY

                self.report({'ERROR'}, "Selected object '" + target_obj.name + "' is not a BODY or a GEOMETRY (mesh attached to a body). Landmarks must be parented to BODIES or GEOMETRIES. Operation cancelled")
                return {'FINISHED'}
            
            elif target_obj['MuSkeMo_type'] == 'GEOMETRY':
                
                if target_obj['Attached to'] == 'no body': #if not attached to a body, we will create a body and attach it automatically
                    
                    create_parent_body = True
                
                else:    

                    target_obj = target_obj.parent
                    self.report({'WARNING'}, "The landmark was attached to the target mesh's parent body '" + target_obj.name + "'.")
                
                   

            elif target_obj['MuSkeMo_type'] == 'GEOM_PRIMITIVE':

                create_parent_body = True
                attachment_message = "GEOM_PRIMITIVE converted to GEOMETRY. "

                del target_obj['MuSkeMo_type']

        else: #if it's not a MuSkeMo BODY, it can still get a landmark if it is a Mesh. If the Mesh has no parent body, we create a new body for this purpose.

            if target_obj.type != 'MESH': #if it's not a mesh, throw an error and don't create the landmark

                self.report({'ERROR'}, "Selected object '" + target_obj.name + "' is not a BODY or a mesh. Landmarks must be parented to BODIES or meshes. Operation cancelled")
                return {'FINISHED'}
            
            elif not target_obj.parent: #if the mesh has no parent
                create_parent_body = True
                
            elif target_obj.parent.get('MuSkeMo_type')!= 'BODY': #if target mesh's parent object is not a  BODY, throw an error
                self.report({'ERROR'}, "Selected mesh '" + target_obj.name + "' has a parent that is not a BODY. You must remove the mesh's parent before trying again. Operation cancelled")
                return {'FINISHED'}
            
            else: #target meshes's parent is a MuSkeMo body, and we make that the target object.
                target_obj = target_obj.parent
                self.report({'WARNING'}, f"The landmark was attached to the target mesh's parent body '{target_obj.name}'.")

        #if we trigger the creation of a parent body for an unparented mesh, we create a new body, and assign the target_obj
        #as visual geometry, and make the parent body the new target_obj
        if create_parent_body: 

            from .create_body_func import create_body

            mesh = target_obj
            pbodyname = mesh.name + '_pbody'
            parent_body = bpy.data.objects.get(pbodyname)

            if parent_body is None:
                create_body(
                    name=pbodyname,
                    size=muskemo.axes_size,
                    self=self,
                    collection_name=muskemo.body_collection,
                )
                parent_body = bpy.data.objects[pbodyname]
                body_collection = bpy.data.collections[muskemo.body_collection]
                # Blender can create the body in another collection if the requested layer is excluded.
                previous_collections = parent_body.users_collection
                if body_collection not in previous_collections:
                    body_collection.objects.link(parent_body)
                    for collection in previous_collections:
                        collection.objects.unlink(parent_body)
                parent_description = "new parent body"
            else:
                parent_description = "existing parent body"

            mesh.select_set(True)
            if parent_body.name in context.view_layer.objects:
                parent_body.select_set(True)
            # The configured body collection may be hidden, so pass both objects explicitly.
            with context.temp_override(selected_objects=[mesh, parent_body]):
                bpy.ops.body.attach_visual_geometry()
            target_obj = parent_body
            self.report(
                {'WARNING'},
                f"{attachment_message}The landmark will be attached to the {parent_description} '{target_obj.name}'.",
            )


        #### All of this should be moved over to a separate creation function

        target_loc = bpy.context.scene.cursor.location
        
        from .create_landmark_func import create_landmark

        create_landmark(landmark_name = landmark_name, 
                        landmark_radius =landmark_radius, 
                        collection_name = colname, 
                        pos_in_global = target_loc, 
                        is_global = True, 
                        parent_body = target_obj.name)
        ### Empty the landmark name input

        muskemo.landmark_name = ''

        #Restore selection state
        sel_obj_backup[0].select_set(True)
        return {'FINISHED'}
            

class VIEW3D_PT_landmark_panel(VIEW3D_PT_MuSkeMo, Panel):  # class naming convention ‘CATEGORY_PT_name’

    bl_context = "objectmode"
    bl_idname = 'VIEW3D_PT_landmark_panel'
    
    
    bl_label = "Landmark & marker panel"  # found at the top of the Panel
    
    
    bl_options = {'DEFAULT_CLOSED'}
    

    def draw(self, context):
       
        
        scene = context.scene
        muskemo = scene.muskemo

        # Row for landmark name
        row = self.layout.row()
        split = row.split(factor=0.5)
        split.label(text="Landmark Name")
        split.prop(muskemo, "landmark_name", text="")

        # Row for landmark collection
        row = self.layout.row()
        split = row.split(factor=0.5)
        split.label(text="Landmark Collection")
        split.prop(muskemo, "landmark_collection", text="")


        self.layout.row()
        row = self.layout.row()
        row.operator("landmark.create_landmark", text="Create landmark")
       

        self.layout.row()
        row = self.layout.row()
        row.prop(muskemo, "landmark_radius")
