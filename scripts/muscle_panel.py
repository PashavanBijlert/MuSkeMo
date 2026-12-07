
# give Python access to Blender's functionality
import bpy

from math import nan
from mathutils import (Vector)
import numpy as np

from bpy.types import (Panel,
                        Operator,
                        )

import os
import csv
import time

from .. import VIEW3D_PT_MuSkeMo


## Setting and getting socket values - Muscles have many geometry node inputs that are accesible via the modifier input, known as sockets. 
# Pre Blender 5.2, these were hardcoded by number(e.g. modifier["Socket_1"]). After Blender 5.2, this was implemented more gracefully, but to maintain backwards compatibility,
# I've added getter and setter functions here that should be used for setting and getting modifier inputs.

#Helper function to help set modifier socket inputs
def set_socket(modifier, socket_name, value):

    socket_identifier = modifier.node_group.interface.items_tree[socket_name].identifier #results in e.g. "Socket_0"
    if bpy.app.version >= (5, 2, 0):
        getattr(modifier.properties.inputs, socket_identifier).value = value
    else:
        modifier[socket_identifier] = value

def get_socket(modifier, socket_name): #get the value from a socket / modifier input by inputting the name of the socket
    socket_identifier = modifier.node_group.interface.items_tree[socket_name].identifier #results in e.g. "Socket_0"
    if bpy.app.version >= (5, 2, 0):
        return getattr(modifier.properties.inputs, socket_identifier).value
    else:
        return modifier[socket_identifier]        




class CreateNewMuscleOperator(Operator):
    bl_idname = "muscle.create_new_muscle"
    bl_label = "Creates a new muscle, with a single point the 3D cursor location. Select the body to parent the new point to, then press the button."  #not sure what bl_label does, bl_description gives a hover tooltip
    bl_description = "Creates a new muscle, with a single point the 3D cursor location. Select the body to parent the new point to, then press the button."
    
    def execute(self, context):
        
        muskemo = bpy.context.scene.muskemo

        sel_obj = bpy.context.selected_objects  #should be the body that you want to parent the point to
        colname = muskemo.muscle_collection #the collection in which the muscle should be placed
        active_obj =  bpy.context.view_layer.objects.active
        
        muscle_name = muskemo.musclename

        #error if no name
        if not muscle_name:
            self.report({'ERROR'}, "You forgot to enter a name for the new muscle. Operation cancelled")
            return {'FINISHED'}
        #error if non unique name
        if muscle_name in bpy.data.objects:
            self.report({'ERROR'}, "An object with the name '" + muscle_name + "' already exists in the scene. Please choose a different (unique) name for the new muscle. Operation cancelled")
            return {'FINISHED'}
        
        # throw an error if no objects are selected     
        if (len(sel_obj) < 1):
            self.report({'ERROR'}, "No objects selected. Select the target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}
        
        # throw an error if no objects are selected     
        if (len(sel_obj) > 1):
            self.report({'ERROR'}, "Too many objects selected. Only select the target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}
        
        muskemo_objects = [obj for obj in sel_obj if 'MuSkeMo_type' in obj]

        # throw an error if no objects are selected     
        if (len(muskemo_objects) < 1):
            self.report({'ERROR'}, "The selected object was not created by MuSkeMo. Select the target body to parent the new muscle point to and try again. Operation cancelled")
            return {'FINISHED'}

        selected_bodies = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='BODY']

        
        # throw an error if no objects are selected     
        if (len(selected_bodies) < 1):
            self.report({'ERROR'}, "You didn't select a body. Select one muscle, and one target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}    

        body = selected_bodies[0]

        body_name = body.name

        
        for obj in sel_obj:
            obj.select_set(False)

        from .create_muscle_func import create_muscle  #import muscle creation function

        point_position = bpy.context.scene.cursor.location
        create_muscle(muscle_name = muscle_name, point_position = point_position, 
                      collection_name=colname,
                          body_name = body_name)
        
               
        muskemo.musclename = '' #reset the muscle name after creation    
        
        # select newly created muscle

        bpy.data.objects[muscle_name].select_set(True)

        return {'FINISHED'}


class AddMusclepointOperator(Operator):
    bl_idname = "muscle.add_muscle_point"
    bl_label = "Adds a viapoint to the muscle selected muscle at the 3D cursor location. Select the target muscle, and a body to parent the new point to, then press the button."  #not sure what bl_label does, bl_description gives a hover tooltip
    bl_description = "Adds a viapoint to the muscle selected muscle at the 3D cursor location. Select the target muscle, and a body to parent the new point to, then press the button."
    
    def execute(self, context):

       
        sel_obj = bpy.context.selected_objects  #should be the body that you want to parent the point to
        colname = bpy.context.scene.muskemo.muscle_collection #the collection in which the muscle should be placed
        active_obj =  bpy.context.view_layer.objects.active
        # throw an error if no objects are selected     
        if (len(sel_obj) < 2):
            self.report({'ERROR'}, "Too few objects selected. Select a muscle, and the target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}
        
        # throw an error if no objects are selected     
        if (len(sel_obj) > 2):
            self.report({'ERROR'}, "Too many objects selected. Select a muscle, and the target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}
        
        muskemo_objects = [obj for obj in sel_obj if 'MuSkeMo_type' in obj]

        # throw an error if no objects are selected     
        if (len(muskemo_objects) < 2):
            self.report({'ERROR'}, "One or more of the selected objects was not created by MuSkeMo. Select a muscle, and the target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}

        selected_bodies = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='BODY']

        # throw an error if two objects are selected     
        if (len(selected_bodies) > 1):
            self.report({'ERROR'}, "You selected two bodies. Select one muscle, and one target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}

        # throw an error if no objects are selected     
        if (len(selected_bodies) < 1):
            self.report({'ERROR'}, "You didn't select a body. Select one muscle, and one target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}    

        body = selected_bodies[0]

        body_name = body.name

        selected_muscles = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='MUSCLE']

        # throw an error if two objects are selected     
        if (len(selected_muscles) > 1):
            self.report({'ERROR'}, "You selected two muscles. Select one muscle, and one target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}

        # throw an error if no objects are selected     
        if (len(selected_muscles) < 1):
            self.report({'ERROR'}, "You didn't select a muscles. Select one muscle, and one target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}    

        muscle = selected_muscles[0]

        muscle_name = muscle.name  
        

        for obj in sel_obj:
            obj.select_set(False)

        from .create_muscle_func import create_muscle  #import muscle creation function

        point_position = bpy.context.scene.cursor.location
        create_muscle(muscle_name = muscle_name, point_position = point_position, 
                      collection_name=colname,
                          body_name = body_name)
        
               
        # restore saved state of selection
        bpy.context.view_layer.objects.active = active_obj
        for obj in sel_obj:
            obj.select_set(True)
        
        return {'FINISHED'}



    
class InsertMusclePointOperator(Operator):
    bl_idname = "muscle.insert_muscle_point"
    bl_label = "Inserts a point in the muscle after the user specified point (starting with 1)"
    bl_description = "Inserts a point in the muscle after the user specified point (starting with 1)"
    
    def execute(self, context):
        
        
        insert_after = bpy.context.scene.muskemo.insert_point_after
        
                
        active_obj = bpy.context.active_object  #should be the body that you want to parent the point to
        sel_obj = bpy.context.selected_objects  #should be the body that you want to parent the point to

         # throw an error if no objects are selected     
        if (len(sel_obj) < 2):
            self.report({'ERROR'}, "Too few objects selected. Select a muscle, and the target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}
        
        # throw an error if no objects are selected     
        if (len(sel_obj) > 2):
            self.report({'ERROR'}, "Too many objects selected. Select a muscle, and the target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}
        
        muskemo_objects = [obj for obj in sel_obj if 'MuSkeMo_type' in obj]

        # throw an error if no objects are selected     
        if (len(muskemo_objects) < 2):
            self.report({'ERROR'}, "One or more of the selected objects was not created by MuSkeMo. Select a muscle, and the target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}

        selected_bodies = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='BODY']

        # throw an error if two objects are selected     
        if (len(selected_bodies) > 1):
            self.report({'ERROR'}, "You selected two bodies. Select one muscle, and one target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}

        # throw an error if no objects are selected     
        if (len(selected_bodies) < 1):
            self.report({'ERROR'}, "You didn't select a body. Select one muscle, and one target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}    

        body = selected_bodies[0]

        body_name = body.name

        selected_muscles = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='MUSCLE']

        # throw an error if two objects are selected     
        if (len(selected_muscles) > 1):
            self.report({'ERROR'}, "You selected two muscles. Select one muscle, and one target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}

        # throw an error if no objects are selected     
        if (len(selected_muscles) < 1):
            self.report({'ERROR'}, "You didn't select a muscles. Select one muscle, and one target body to parent the new muscle point to. Operation cancelled")
            return {'FINISHED'}    

        muscle = selected_muscles[0]

        muscle_name = muscle.name  

        # throw an error if insert after is bigger or equal to the length of the curve
        if insert_after >= len(muscle.data.splines[0].points): 
            self.report({'ERROR'}, "You are trying to add a point at the end of the curve. Use the 'Add muscle point' button for that. Operation cancelled")
            return {'FINISHED'}
        

        for obj in sel_obj:
            obj.select_set(False)

        curve = bpy.data.objects[muscle_name]
        curve.select_set(True)
        bpy.context.view_layer.objects.active = curve  #make curve the active object
        bpy.ops.object.mode_set(mode='EDIT', toggle=False) 
        points = curve.data.splines[0].points

        bpy.ops.curve.select_all(action='DESELECT') # new

        points[insert_after-1].select = True
        points[insert_after].select = True
        bpy.ops.curve.subdivide()

        points[insert_after].co = bpy.context.scene.cursor.location.to_4d()

        bpy.ops.curve.select_all(action='DESELECT') # new
        bpy.ops.object.mode_set(mode='OBJECT', toggle=False) 

        ### hook point to body
        obj = curve
        modnamelist = [x.name for x in obj.modifiers]
        
        p_number = 1                    
        modname = 'hook' + '_ins_point_' + str(p_number) + '_' + body_name
        while modname in modnamelist:
            p_number = p_number+1
            modname = 'hook' + '_ins_point_' + str(p_number) + '_' + body_name
        
                
        obj.modifiers.new(name=modname, type='HOOK')
        obj.modifiers[modname].object = body        

        

        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.curve.select_all(action='DESELECT') 

        curve.data.splines[0].points[insert_after].select = True

          
        bpy.ops.object.hook_assign(modifier = modname)

        #bpy.ops.curve.select_all(action='DESELECT') 

        for point in curve.data.splines[0].points:
            point.select = False


        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.ops.object.select_all(action='DESELECT')
                        
        # Insert the new Hook immediately after the Hook controlling the preceding curve point
        previous_point_index = insert_after - 1

        previous_hook_index = next(
            i for i, mod in enumerate(obj.modifiers)
            if mod.type == 'HOOK'
            and previous_point_index in mod.vertex_indices
        )

        hook_index = obj.modifiers.find(modname)
        obj.modifiers.move(hook_index, previous_hook_index + 1)

        ### restore selection state
        bpy.context.view_layer.objects.active = active_obj
        for obj in sel_obj:
            obj.select_set(True)        
                
        
        return {'FINISHED'}    
    
class UpdateMuscleVizRadiusOperator(Operator):
    bl_idname = "muscle.update_muscle_viz_radius"
    bl_label = "Update the muscle visualization radius of the muscle line segments (not the volumetric muscles)"
    bl_description = "Update the muscle visualization radius of the muscle line segments (not the volumetric muscles)"

    def execute(self, context):

        MuSkeMo_objects = [x for x in bpy.data.objects if 'MuSkeMo_type' in x]
        muscles = [x for x in MuSkeMo_objects if x['MuSkeMo_type']=='MUSCLE']
        
        muscle_visualization_radius = bpy.context.scene.muskemo.muscle_visualization_radius

        
        for muscle in muscles:
            modifier = muscle.modifiers[muscle.name + '_SimpleMuscleViz']
            socket_name = "Radius"

            set_socket(modifier, socket_name, muscle_visualization_radius)
            modifier.node_group.interface_update(bpy.context)
        
        #update the merge by distance value based on the desired radius
        bpy.data.node_groups['SimpleMuscleNode'].nodes['Merge by Distance'].inputs['Distance'].default_value = muscle_visualization_radius * 0.13
        
        return {'FINISHED'}

class CreateWrappingGeometryOperator(Operator):
    bl_idname = "muscle.create_wrapping_geometry"
    bl_label = "Create a wrapping geometry object which can be assigned to a muscle."
    bl_description = "Create a wrapping geometry object which can be assigned to a muscle."



    def execute(self, context):

        muskemo = bpy.context.scene.muskemo
        name = muskemo.wrap_geom_name
        wrap_geom_type = muskemo.wrap_geom_type
        collection_name = muskemo.wrap_geom_collection

        if not name:
            self.report({'ERROR'}, "Fill in a desired wrapping geometry name before creating one. Operation aborted")
            return {'FINISHED'} 
        
        if name in bpy.data.objects:
            self.report({'ERROR'}, "Object with the name '" + name + "' already exists in the Blender scene. Please choose a unique name for this wrapping geometry. Operation aborted")
            return {'FINISHED'} 
    
        from .create_wrapgeom_func import create_wrapgeom

        if wrap_geom_type == 'Cylinder':

            dimensions = {}
            dimensions['radius'] = 0.05
            dimensions['height'] = 0.1


        elif wrap_geom_type == 'Sphere':

            dimensions = {}
            dimensions['radius'] = 0.05


        elif wrap_geom_type == 'Ellipsoid':

            dimensions = {}
            dimensions['radius_x'] = 0.05
            dimensions['radius_y'] = 0.075
            dimensions['radius_z'] = 0.1


        create_wrapgeom(name, wrap_geom_type, collection_name,
                parent_body='not_assigned', 
                pos_in_global=[nan] * 3,
                or_in_global_XYZeuler=[nan] * 3, 
                or_in_global_quat=[nan] * 4,
                pos_in_parent_frame=[nan] * 3,
                or_in_parent_frame_XYZeuler=[nan] * 3, 
                or_in_parent_frame_quat=[nan] * 4,
                dimensions = dimensions,
                )
            
        muskemo.wrap_geom_name = "" #reset the name after object creation.   
        return {'FINISHED'}
    
class CreateWrapGeomFromGeomPrimitiveOperator(Operator):
    bl_idname = "muscle.wrapping_geometry_from_geom_primitive"
    bl_label = "Create a wrapping geometry object from fitted spheres, cylinders, and ellipsoids, which can be assigned to a muscles. Select the fitted objects, and press the button."
    bl_description = "Create a wrapping geometry object from fitted spheres, cylinders, and ellipsoids, which can be assigned to a muscles. Select the fitted objects, and press the button."
    bl_options = {"UNDO"}

    def execute(self, context):

        muskemo = bpy.context.scene.muskemo
        collection_name = muskemo.wrap_geom_collection
          
        from .create_wrapgeom_func import create_wrapgeom
        from .quaternions import quat_from_matrix

        sel_obj = bpy.context.selected_objects  #should be the geom primitives

        for obj in sel_obj: #loop over selected objects

            if obj.get('MuSkeMo_type') == 'GEOM_PRIMITIVE': 
                
                if 'cylinder_height' in obj:

                    wrap_geom_type = 'Cylinder'

                    dimensions = {}
                    dimensions['radius'] = obj['cylinder_radius']
                    dimensions['height'] = obj['cylinder_height']
                    


                elif 'sphere_radius' in obj:

                    wrap_geom_type = 'Sphere'

                    dimensions = {}
                    dimensions['radius'] = obj['sphere_radius']


                elif 'ellipsoid_radii' in obj:

                    wrap_geom_type = 'Ellipsoid'
                    
                    ellipsoid_radii = tuple(obj['ellipsoid_radii'])
                    dimensions = {}
                    dimensions['radius_x'] = ellipsoid_radii[0]
                    dimensions['radius_y'] = ellipsoid_radii[1]
                    dimensions['radius_z'] = ellipsoid_radii[2]

                else:
                    self.report({'WARNING'}, "Selected object '" +  obj.name + "' was not a sphere, ellipsoid, or cylinder. Skipping this object.")
                    continue

                    
                base_name = obj.name + '_wrapGeom'
                name = base_name
                
                #ensure unique names
                i = 1
            
                while name in bpy.data.objects:
                    name = f"{base_name}_{i}" #
                    i += 1

                pos_in_global = list(obj.matrix_world.translation)
                or_in_global_quat = quat_from_matrix(obj.matrix_world.to_3x3())


                create_wrapgeom(name, wrap_geom_type, collection_name,
                        parent_body='not_assigned', 
                        pos_in_global=pos_in_global,
                        or_in_global_XYZeuler=[nan] * 3, 
                        or_in_global_quat=or_in_global_quat,
                        pos_in_parent_frame=[nan] * 3,
                        or_in_parent_frame_XYZeuler=[nan] * 3, 
                        or_in_parent_frame_quat=[nan] * 4,
                        dimensions = dimensions,
                        )
            
            else:
                self.report({'ERROR'}, "Selected objects were not 'GEOM_PRIMITIVES' created by MuSkeMo's object fitters. Operation aborted")
                return {'FINISHED'} 

        
        return {'FINISHED'}


class AssignWrapGeomParentOperator(Operator):
    bl_idname = "muscle.assign_wrap_parent_body"
    bl_label = "Assigns a parent body to 1+ wrapping geometries. Select both the parent body and the wrapping geometries(s), then press the button."
    bl_description = "Assigns a parent body to 1+ wrapping geometries. Select both the parent body and the wrapping geometries(s), then press the button."
    bl_options = {"UNDO"} #enable undoing

    def execute(self, context):
        
        sel_obj = bpy.context.selected_objects  #should be the parent body and the wrap
        
        
              
        # throw an error if no objects are selected     
        if (len(sel_obj) < 2):
            self.report({'ERROR'}, "Too few objects selected. Select the parent body and the target wrapping geometry.")
            return {'FINISHED'}
        
              
                
        target_wraps = [s_obj for s_obj in sel_obj if s_obj.get('MuSkeMo_type') == 'WRAP']
        if (len(target_wraps) < 1):
            self.report({'ERROR'}, "You did not select any wrapping geometries. Operation cancelled.")
            return {'FINISHED'}

        
        non_wrap_objects = [s_obj for s_obj in sel_obj if s_obj not in target_wraps]  #get the object that's not the wrap
        if len(non_wrap_objects)<1:
            self.report({'ERROR'}, "You only selected wrapping geometries. You must also select one target body. Operation cancelled.")
            return {'FINISHED'}
        
        if len(non_wrap_objects)>1:
            self.report({'ERROR'}, "You selected more than one object that is not a wrapping geometry. You must select only wrapping geometries and one target body. Operation cancelled.")
            return {'FINISHED'}
        
        parent_body = non_wrap_objects[0] #if len is 1

        if parent_body.get('MuSkeMo_type') != 'BODY':
            self.report({'ERROR'}, "You did not select a target body. Select 1+ wrap objects and a target body. Operation cancelled.")
            return {'FINISHED'}
        
        
            
        ### if none of the previous scenarios triggered an error, set the parent body
        for wrap in target_wraps:
            wrap.parent = parent_body
                
            #this undoes the transformation after parenting
            wrap.matrix_parent_inverse = parent_body.matrix_world.inverted()

            wrap['parent_body'] = parent_body.name


            ### check if parent_body has a local frame, and if yes, compute wrap location in parent frame 
            if parent_body['local_frame'] != 'not_assigned':  #if there is a local reference frame assigned, compute location and rotation in parent
                
                ## import functions euler angles and quaternions from matrix

                from .quaternions import quat_from_matrix
                from .euler_XYZ_body import euler_XYZbody_from_matrix

                frame = bpy.data.objects[parent_body['local_frame']]

                gRb = frame.matrix_world.to_3x3()  #rotation matrix of the frame, local to global
                bRg = gRb.copy()
                bRg.transpose()
        
                frame_or_g = frame.matrix_world.translation    
             
                wrap_pos_g = wrap.matrix_world.translation #location of the wrap
                gRb_wrap = wrap.matrix_world.to_3x3() #gRb rotation matrix of wrap
                wrap_pos_in_parent = bRg @ (wrap_pos_g - frame_or_g) #location in parent of wrap
                                              
                b_R_wrapframe = bRg @ gRb_wrap #rotation matrix from wrap frame to parent frame - decompose this for orientation in parent
                
                wrap_or_in_parent_euler = euler_XYZbody_from_matrix(b_R_wrapframe) #XYZ body-fixed decomposition of orientation in parent
                wrap_or_in_parent_quat = quat_from_matrix(b_R_wrapframe) #quaternion decomposition of orientation in parent
                
                wrap['pos_in_parent_frame'] = wrap_pos_in_parent
                wrap['or_in_parent_frame_XYZeuler'] = wrap_or_in_parent_euler
                wrap['or_in_parent_frame_quat'] = wrap_or_in_parent_quat 
            
        return {'FINISHED'}    

class ClearWrapGeomParentOperator(Operator):
    bl_idname = "muscle.clear_wrap_parent_body"
    bl_label = "Clears the parent body assigned to selected wrapping geometrie(s). Select the target geometrie(s), then press the button."
    bl_description = "Clears the parent body assigned to selected wrapping geometrie(s). Select the target geometrie(s), then press the button."
    
    def execute(self, context):
        
        sel_obj = bpy.context.selected_objects  #should be the parent body and the wrap

        # throw an error if no objects are selected     
        if (len(sel_obj) == 0):
            self.report({'ERROR'}, "No wrap selected. Select the target wrap(s) and try again.")
            return {'FINISHED'}
            

        for wrap in sel_obj:
            
            if wrap.get('MuSkeMo_type') != 'WRAP':
                self.report({'ERROR'}, "Object with the name '" + wrap.name + "' is not a wrapping geometry. Skipping this object.")
                continue

            try: wrap.parent.name
            
            except: #throw an error if the wrap has no parent
                self.report({'ERROR'}, "Wrap geometry with the name '" + wrap.name + "' does not have a parent body. Skipping this wrap.")
                continue
            
                                
            ### if none of the previous scenarios triggered an error, clear the parent body
            
            
            #clear the parent, without moving the wrap
            parented_worldmatrix = wrap.matrix_world.copy() 
            wrap.parent = None
            wrap.matrix_world = parented_worldmatrix   
            
            wrap['parent_body'] = 'not_assigned'

            wrap['pos_in_parent_frame'] = [nan, nan, nan]
            wrap['or_in_parent_frame_XYZeuler'] = [nan, nan, nan]
            wrap['or_in_parent_frame_quat'] = [nan, nan, nan, nan]
            


        return {'FINISHED'}



class AssignWrappingOperator(Operator):
    bl_idname = "muscle.assign_wrapping"
    bl_label = "Assign selected wrapping to the active muscle, after the specified point index (starting at 1). Currently only cylinders supported."
    bl_description = "Assign selected wrapping to the active muscle, after the specified point index (starting at 1). Currently only cylinders supported."
    
    def execute(self, context):
        
        #insert_after = bpy.context.scene.muskemo.insert_point_after
        
        sel_obj = bpy.context.selected_objects  #should be the wrap object and the muscle you want to assign it to

        # throw an error if no objects are selected     
        if (len(sel_obj) < 2):
            self.report({'ERROR'}, "Too few objects selected. Select a muscle, and the wrap you want to assign to it. Operation cancelled")
            return {'FINISHED'}
        
        # throw an error if no objects are selected     
        if (len(sel_obj) > 2):
            self.report({'ERROR'}, "Too many objects selected. Select a muscle, and the wrap you want to assign to it. Operation cancelled")
            return {'FINISHED'}
        
        muskemo_objects = [obj for obj in sel_obj if 'MuSkeMo_type' in obj]

        # throw an error if no objects are selected     
        if (len(muskemo_objects) < 2):
            self.report({'ERROR'}, "One or more of the selected objects was not created by MuSkeMo. Select a muscle, and the wrap you want to assign to it. Operation cancelled")
            return {'FINISHED'}

        selected_muscles = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='MUSCLE']

        # throw an error if two objects are selected     
        if (len(selected_muscles) > 1):
            self.report({'ERROR'}, "You selected two muscles. Select one muscle, and the wrap you want to assign to it. Operation cancelled")
            return {'FINISHED'}

        # throw an error if no objects are selected     
        if (len(selected_muscles) < 1):
            self.report({'ERROR'}, "You didn't select a muscle. Select one muscle, and the wrap you want to assign to it. Operation cancelled")
            return {'FINISHED'}    

        muscle_obj = selected_muscles[0]
        muscle_name = muscle_obj.name
       
        selected_wraps = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='WRAP']

        # throw an error if two objects are selected     
        if (len(selected_wraps) > 1):
            self.report({'ERROR'}, "You selected two wraps. Select one muscle, and the wrap you want to assign to it. Operation cancelled")
            return {'FINISHED'}

        # throw an error if no objects are selected     
        if (len(selected_wraps) < 1):
            self.report({'ERROR'}, "You didn't select a wrap. Select one muscle, and the wrap you want to assign to it. Operation cancelled")
            return {'FINISHED'}    

        wrap_obj = selected_wraps[0]
        wrap_obj_name = wrap_obj.name
        
        # Throw an error if wrap object has non-unit scale

        if wrap_obj.scale != Vector((1.0, 1.0, 1.0)):
            self.report({'ERROR'}, "The wrap object has been scaled using Blender's scale tool, instead of using the geometry node modifier input for dimensions such as radius or height. Reset the scale to 1, set the desired dimensions via the modifier input (under the Wrench icon), then try again. Operation cancelled.")
            return {'FINISHED'}


        for obj in sel_obj:
            obj.select_set(False)

        from .assign_muscle_wrap_func import assign_muscle_wrap

        assign_muscle_wrap(wrap_obj_name = wrap_obj_name, muscle_name = muscle_name, self = self)

        ## Experimental wrapping warnings.
        if wrap_obj['wrap_type'].upper() == 'SPHERE':
            self.report({'WARNING'}, "Spherical wrapping is currently experimental in MuSkeMo, so use with caution.")

        ## Experimental wrapping warnings.
        if wrap_obj['wrap_type'].upper() == 'ELLIPSOID':
            self.report({'WARNING'}, "Ellipsoid wrapping is currently experimental in MuSkeMo, so use with caution.")    


        return {'FINISHED'}


class ClearWrappingOperator(Operator):
    bl_idname = "muscle.clear_wrapping"
    bl_label = "Clear selected wrapping from the active muscle. Select the wrap geometry, and ensure the muscle is filled into the panel."
    bl_description = "Clear selected wrapping from the active muscle. Select the wrap geometry, and ensure the muscle is filled into the panel."
    
    def execute(self, context):
                
        #insert_after = bpy.context.scene.muskemo.insert_point_after

        sel_obj = bpy.context.selected_objects  #should be the wrap object and the muscle you want to assign it to

        
        # throw an error if no objects are selected     
        if (len(sel_obj) < 2):
            self.report({'ERROR'}, "Too few objects selected. Select a muscle, and a wrap that is assigned to it. Operation cancelled")
            return {'FINISHED'}
        
        # throw an error if no objects are selected     
        if (len(sel_obj) > 2):
            self.report({'ERROR'}, "Too many objects selected. Select a muscle, and a wrap that is assigned to it. Operation cancelled")
            return {'FINISHED'}
        
        muskemo_objects = [obj for obj in sel_obj if 'MuSkeMo_type' in obj]

        # throw an error if no objects are selected     
        if (len(muskemo_objects) < 2):
            self.report({'ERROR'}, "One or more of the selected objects was not created by MuSkeMo. Select a muscle, and a wrap that is assigned to it. Operation cancelled")
            return {'FINISHED'}

        selected_muscles = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='MUSCLE']

        # throw an error if two objects are selected     
        if (len(selected_muscles) > 1):
            self.report({'ERROR'}, "You selected two muscles. Select one muscle, and a wrap that is assigned to it. Operation cancelled")
            return {'FINISHED'}

        # throw an error if no objects are selected     
        if (len(selected_muscles) < 1):
            self.report({'ERROR'}, "You didn't select a muscle. Select one muscle, and a wrap that is assigned to it. Operation cancelled")
            return {'FINISHED'}    

        muscle_obj = selected_muscles[0]
        muscle_name = muscle_obj.name
       
        selected_wraps = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='WRAP']

        # throw an error if two objects are selected     
        if (len(selected_wraps) > 1):
            self.report({'ERROR'}, "You selected two wraps. Select one muscle, and a wrap that is assigned to it. Operation cancelled")
            return {'FINISHED'}

        # throw an error if no objects are selected     
        if (len(selected_wraps) < 1):
            self.report({'ERROR'}, "You didn't select a wrap. Select one muscle, and a wrap that is assigned to it. Operation cancelled")
            return {'FINISHED'}    

        wrap_obj = selected_wraps[0]
        wrap_obj_name = wrap_obj.name
        

        for obj in sel_obj:
            obj.select_set(False)
  

        geonode_name = muscle_name + '_wrap_' + wrap_obj_name #name of the geometry node modifier

       
        if geonode_name not in muscle_obj.modifiers: #if the modifier is not in the modifier stack
            self.report({'ERROR'}, "The wrap object '" + wrap_obj_name + "' is not currently assigned to the muscle '" + muscle_name + "', so it cannot be cleared. Operation cancelled")
            return {'FINISHED'}

        #remove the modifier from the muscle
        muscle_obj.modifiers.remove(muscle_obj.modifiers[geonode_name])

        #update the target_muscles property of the wrapping geometry
        wrap_obj['target_muscles'] = wrap_obj['target_muscles'].replace(muscle_name + ';','') #remove the muscle and the delimiter

        if not wrap_obj['target_muscles']: #if the wrap now has no muscles assigned
            wrap_obj['target_muscles'] = 'not_assigned'


        return{'FINISHED'}



class SingleDOFLengthMomentArmOperator(Operator):
    bl_idname = "muscle.single_dof_length_moment_arm"
    bl_label = "Compute the length and moment arm of the active muscle for a single degree of freedom. You can choose to plot the data, or export it for later analyses."
    bl_description = "Compute the length and moment arm of the active muscle for a single degree of freedom. You can choose to plot the data, or export it for later analyses."
    
    
    def execute(self, context):

        time1 = time.time() 
        #insert_after = bpy.context.scene.muskemo.insert_point_after
        muskemo = bpy.context.scene.muskemo

        
        joint_1_dof = muskemo.joint_1_dof
        joint_1_ranges = muskemo.joint_1_ranges
        angle_step_size = muskemo.angle_step_size

        sel_obj = bpy.context.selected_objects  #should be the body that you want to parent the point to
        ###########
        # throw an error if no objects are selected     
        if (len(sel_obj) < 2):
            self.report({'ERROR'}, "Too few objects selected. Select a muscle, and a joint you would like to rotate. Operation cancelled")
            return {'FINISHED'}
        
        # throw an error if no objects are selected     
        if (len(sel_obj) > 2):
            self.report({'ERROR'}, "Too many objects selected. Select a muscle, and a joint you would like to rotate. Operation cancelled")
            return {'FINISHED'}
        
        muskemo_objects = [obj for obj in sel_obj if 'MuSkeMo_type' in obj]

        # throw an error if no objects are selected     
        if (len(muskemo_objects) < 2):
            self.report({'ERROR'}, "One or more of the selected objects was not created by MuSkeMo. Select a muscle, and a joint you would like to rotate. Operation cancelled")
            return {'FINISHED'}

        selected_muscles = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='MUSCLE']

        # throw an error if two objects are selected     
        if (len(selected_muscles) > 1):
            self.report({'ERROR'}, "You selected two muscles. Select one muscle, and a joint you would like to rotate. Operation cancelled")
            return {'FINISHED'}

        # throw an error if no objects are selected     
        if (len(selected_muscles) < 1):
            self.report({'ERROR'}, "You didn't select a muscle. Select one muscle, and a joint you would like to rotate. Operation cancelled")
            return {'FINISHED'}    

        muscle = selected_muscles[0]
        muscle_name = muscle.name
       
        selected_joints = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='JOINT']

       
        # throw an error if no objects are selected     
        if (len(selected_joints) < 1):
            self.report({'ERROR'}, "You didn't select a joint. Select one muscle, and a joint you would like to rotate. Operation cancelled")
            return {'FINISHED'}    

        joint = selected_joints[0]
        active_joint_1 = joint.name
        

        for obj in sel_obj:
            obj.select_set(False)
        

        if joint_1_ranges[0] == joint_1_ranges[1]:
            self.report({'ERROR'}, "Joint 1 ranges should not be equal to each other. Operation cancelled")
            return {'FINISHED'}

        #######

        muscle_with_wrap = False
        if any(['wrap' in x.name.lower() for x in muscle.modifiers]):### if the muscle has a wrap modifier, use the slightly slower approach to calc the muscle length
    
            muscle_with_wrap= True

            #if we have wrapping objects, we up the resolution during moment arm computation for higher accuracy
            wrapmods = [x for x in muscle.modifiers if 'wrap' in x.name.lower()] #the wrap modifiers that this muscle has


            wrap_point_res = []
            wrap_obj_res = []


            for modifier in wrapmods:
                
               
                wrapobj = get_socket(modifier, "Object")
                
               
                wrapobj.modifiers["WrapObjMesh"]

                if wrapobj['wrap_type'] == 'Cylinder':
                    #wrap object resolution
                    wrap_obj_res.append(wrapobj.modifiers["WrapObjMesh"].node_group.nodes['Cylinder'].inputs['Vertices'].default_value)
                    wrapmod = wrapobj.modifiers["WrapObjMesh"]
                    wrapmod.node_group.nodes['Cylinder'].inputs['Vertices'].default_value = 500
                    
                    wrapmod.show_render =not wrapmod.show_render# Toggle visibility to refresh
                    wrapmod.show_render =not wrapmod.show_render


            #wrap curve resolution doesn't seem to be updating before execution of the script?
            for area in context.screen.areas:
                area.tag_redraw() 
            bpy.context.view_layer.update()
                    


        min_range_angle1 = min(joint_1_ranges) #in degrees
        max_range_angle1 = max(joint_1_ranges)
     
        angle_1_range = np.arange(min_range_angle1, max_range_angle1+ angle_step_size, angle_step_size)  #we pad by one extra step on both sides so the gradient is correct for moment arm computation. We also add one step at the end because range always skips the last
        
        # Convert degrees to radians for each angle
        angle_1_range_rad = np.deg2rad(angle_1_range)

        from .euler_XYZ_body import matrix_from_euler_XYZbody
        from .compute_curve_length import compute_curve_length
        
        ## unit_vec will be multiplied by the instantaneous angle, resulting in a 3,1 vector that contains the angle and 2 zeros
        if joint_1_dof == 'Rx':
            unit_vec= np.array([1,0,0])

        elif joint_1_dof == 'Ry':
            unit_vec= np.array([0,1,0])
        
        elif joint_1_dof == 'Rz':
            unit_vec= np.array([0,0,1])


        length = []

        joint_wm_copy = joint.matrix_world.copy() #copy of the current position of the joint world matrix
        depsgraph = bpy.context.evaluated_depsgraph_get()#get the dependency graph

        for angle in angle_1_range_rad: #loop through each desired angle, set the joint in that orientation, compute the muscle length, then rotate the joint back.

            
            #Local frame rotation
            [gRb, bRg] = matrix_from_euler_XYZbody(angle*unit_vec) #rotation matrix for the desired angle
            
            wm = joint.matrix_world #current world matrix
            joint_gRb = wm.to_3x3() #
            translation = wm.translation

                       
            new_wm = joint_gRb@gRb #post multiply by the desired rotation to get a local rotation

            new_wm = new_wm.to_4x4()       
            new_wm.translation = translation
            joint.matrix_world = new_wm

            #Compute length in this position
            length.append(compute_curve_length(muscle_name, depsgraph))

            #reset to original position.  ### we reset the position each time. This is not costlier than simply progressing from min to max, as long as you don't update the despgraph after resetting the joint position.

            joint.matrix_world = joint_wm_copy

        #restore the wrapping resolutions
        if muscle_with_wrap:

            for i,modifier in enumerate(wrapmods):
                
                #wrap curve res
                # modifier["Socket_10"] = wrap_point_res[i]
                # wrapobj = modifier["Socket_2"]

                wrapobj.modifiers["WrapObjMesh"]

                if wrapobj['wrap_type'] == 'Cylinder':
                    #wrap object resolution
                    wrapobj.modifiers["WrapObjMesh"].node_group.nodes['Cylinder'].inputs['Vertices'].default_value = wrap_obj_res[i]

            #print(wrap_point_res)
            #print(wrap_obj_res)                

        length_data = {
            "plotname": muscle_name + "_length",
            "x_data": angle_1_range_rad,
            "y_data": length,
            "x_label": "Angle",
            "y_label": "Length",
            "x_unit": "rad",
            "y_unit": "m",
        }


        muscle['length_data'] = length_data
        
        moment_arm = [-x/y for x,y in zip(np.gradient(length), np.gradient(angle_1_range_rad))]


        generate_plot_bool = muskemo.generate_plot_bool
        plot_type = muskemo.plot_type
        convert_to_degrees = muskemo.convert_to_degrees

        if generate_plot_bool: #bool user switch
            print('plotting')

            from .create_2D_plot import create_2D_plot

            plot_data = length_data.copy()

            if plot_type == 'moment arm':
    
                plot_data['plotname'] = plot_data['plotname'].replace('length', 'moment_arm') 
                plot_data['y_label'] = plot_data['y_label'].replace('Length', 'Moment Arm')
                
                length = plot_data['y_data']
                angles_rad = plot_data['x_data']
                
                #moment arm is -dL / dphi. Sign is negative by convention
                moment_arm = [-x/y for x,y in zip(np.gradient(length), np.gradient(angles_rad))]
                plot_data['y_data'] = moment_arm
                

                #TO DO:
                #Separate plotting call where user sets their own plotting parameters
                #Resolution is getting changed and reset, but the wrap curve resolution appears not be active until the operator finishes


            if convert_to_degrees:
                
                plot_data['x_unit'] = 'degrees'
                plot_data['x_data'] = np.rad2deg(plot_data['x_data'])
            
            plot_lower_left = muskemo.plot_lower_left
            plot_dimensions = muskemo.plot_dimensions
            plot_font_scale = muskemo.plot_font_scale
            plot_tick_size = muskemo.plot_tick_size
            plot_curve_thickness = muskemo.plot_curve_thickness
            plot_ticknumber = muskemo.plot_ticknumber    

            create_2D_plot(
                plot_params=plot_data,
                x_ticks=plot_ticknumber[0],
                y_ticks=plot_ticknumber[1],
                plot_lower_left=tuple(plot_lower_left),  # Replace 'plot_origin' with 'plot_lower_left'
                plot_dimensions=tuple(plot_dimensions),  # Specify the visualization range as before
                font_scale=plot_font_scale,
                tick_size = plot_tick_size,
                ylim = (0,0), #xlim and ylim not set from the user preferences when first generating a plot
                xlim = (0,0), 
                curve_thickness = plot_curve_thickness,
            )

        export_data = muskemo.export_length_and_moment_arm


        if export_data: #if the user selects to export, but didn't set a directory, throw a warning and don't export data

            export_dir = muskemo.model_export_directory

            if not export_dir:
                self.report({'WARNING'}, "No export directory set, so muscle length and moment arm data was not be exported. Set the directory then try again.")
                export_data = False

        if export_data:
            
            delimiter = muskemo.delimiter
            filetype = muskemo.export_filetype

            filepath = export_dir + '/' + muscle_name + "_" + active_joint_1 + '_length_moment_arm_' +  "." + filetype

            '''
            sig_dig = muskemo.significant_digits
            number_format = muskemo.number_format  #can be 'e', 'g', or '8f'

            if number_format == 'g':
                number_format = f"{sig_dig}{number_format}"  #if it's g, we add the number of sig digits in front

            elif number_format == 'e':
                number_format = f"{sig_dig-1}{number_format}" #if it's e, we remove one digit (because e exports an extra digit)

            number_format = '.' + number_format
            '''

            # Construct headers
            headers = [
                f"{active_joint_1}_{joint_1_dof}(rad)", 
                "length(m)", 
                "moment_arm(m)"
            ]

            # Combine data into rows
            data = zip(angle_1_range_rad, length, moment_arm)

            # Write to CSV
            with open(filepath, mode='w', newline='') as file:
                writer = csv.writer(file, delimiter=delimiter)
                writer.writerow(headers)  # Write headers
                writer.writerows(data)    # Write data rows

        time2 = time.time()

        print(str(time2-time1))    

        return {"FINISHED"}
    
class Regenerate2DMusclePlotOperator(Operator):
    bl_idname = "muscle.regenerate_2d_plot"
    bl_label = "(Re)generate a muscle's length or moment arm plot using different plotting parameters"
    bl_description = "(Re)generate a muscle's length or moment arm plot using different plotting parameters"
    
    
    def execute(self, context):
        
        muskemo = bpy.context.scene.muskemo

        sel_obj = bpy.context.selected_objects  #should be the body that you want to parent the point to
        
        # throw an error if no objects are selected     
        if (len(sel_obj) < 1):
            self.report({'ERROR'}, "No objects selected. Select one muscle to regenerate a plot. Operation cancelled")
            return {'FINISHED'}
        
        # throw an error if no objects are selected     
        if (len(sel_obj) > 1):
            self.report({'ERROR'}, "Too many objects selected. Select one muscle to regenerate a plot. Operation cancelled")
            return {'FINISHED'}
        
        muskemo_objects = [obj for obj in sel_obj if 'MuSkeMo_type' in obj]

        # throw an error if no objects are selected     
        if (len(muskemo_objects) != 1):
            self.report({'ERROR'}, "The selected object was not created by MuSkeMo. Select one muscle to regenerate a plot. Operation cancelled")
            return {'FINISHED'}

        
        selected_muscles = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='MUSCLE']

        # throw an error if two objects are selected     
        if (len(selected_muscles) != 1):
            self.report({'ERROR'}, "The selected object was not a muscle.Select one muscle to regenerate a plot. Operation cancelled")
            return {'FINISHED'}

       

        muscle = selected_muscles[0]
        muscle_name = muscle.name


        if 'length_data' not in muscle:
            self.report({'ERROR'}, "Target muscle '" + muscle_name + "' does not have any length data associated to it yet which can be plotted. First create this in the Moment arms subpanel. Operation cancelled")
            return {'FINISHED'} 
        
        
        xlim = muskemo.xlim #input as tuple?
        ylim = muskemo.ylim
        plot_lower_left = muskemo.plot_lower_left
        plot_dimensions = muskemo.plot_dimensions
        plot_font_scale = muskemo.plot_font_scale
        plot_tick_size = muskemo.plot_tick_size
        plot_curve_thickness = muskemo.plot_curve_thickness
        plot_ticknumber = muskemo.plot_ticknumber
        plot_type = muskemo.plot_type
        convert_to_degrees = muskemo.convert_to_degrees


        plot_data = muscle['length_data'].to_dict()

        if plot_type == 'moment arm':

            plot_data['plotname'] = plot_data['plotname'].replace('length', 'moment_arm') 
            plot_data['y_label'] = plot_data['y_label'].replace('Length', 'Moment Arm')
            
            length = plot_data['y_data']
            angles_rad = plot_data['x_data']
            
            #moment arm is -dL / dphi. Sign is negative by convention
            moment_arm = [-x/y for x,y in zip(np.gradient(length), np.gradient(angles_rad))]
            plot_data['y_data'] = moment_arm
            

           

        if convert_to_degrees:
            
            plot_data['x_unit'] = 'degrees'
            plot_data['x_data'] = np.rad2deg(plot_data['x_data'])

        from .create_2D_plot import create_2D_plot

                
        create_2D_plot(
            plot_params=plot_data,
            x_ticks=plot_ticknumber[0],
            y_ticks=plot_ticknumber[1],
            plot_lower_left=tuple(plot_lower_left),  # Replace 'plot_origin' with 'plot_lower_left'
            plot_dimensions=tuple(plot_dimensions),  # Specify the visualization range as before
            font_scale=plot_font_scale,
            tick_size = plot_tick_size,
            xlim = tuple(xlim),
            ylim = tuple(ylim),
            curve_thickness = plot_curve_thickness,
        )


        return {'FINISHED'}    
    
class AddLiveLengthViewerNodeOperator(Operator):
    bl_idname = "muscle.add_live_length_viewer"
    bl_label = "View the muscle's instantaneous length in realtime"
    bl_description = "View the muscle's instantaneous length in realtime"
    
    
    def execute(self, context):
        
        sel_obj = bpy.context.selected_objects  #should be the body that you want to parent the point to
        
        # throw an error if no objects are selected     
        if (len(sel_obj) < 1):
            self.report({'ERROR'}, "No objects selected. Select one muscle to add a live length viewer to. Operation cancelled")
            return {'FINISHED'}
        
        # throw an error if no objects are selected     
        if (len(sel_obj) > 1):
            self.report({'ERROR'}, "Too many objects selected. Select one muscle to add a live length viewer to. Operation cancelled")
            return {'FINISHED'}
        
        muskemo_objects = [obj for obj in sel_obj if 'MuSkeMo_type' in obj]

        # throw an error if no objects are selected     
        if (len(muskemo_objects) != 1):
            self.report({'ERROR'}, "The selected object was not created by MuSkeMo. Select one muscle to add a live length viewer to. Operation cancelled")
            return {'FINISHED'}

        
        selected_muscles = [obj for obj in muskemo_objects if obj['MuSkeMo_type']=='MUSCLE']

        # throw an error if two objects are selected     
        if (len(selected_muscles) != 1):
            self.report({'ERROR'}, "The selected object was not a muscle. Select one muscle to add a live length viewer to. Operation cancelled")
            return {'FINISHED'}

       

        muscle = selected_muscles[0]

        

        from .live_length_viewer_node import add_live_length_viewer_node

        add_live_length_viewer_node(muscle)


        return {'FINISHED'}
        
        

    
class VIEW3D_PT_muscle_panel(VIEW3D_PT_MuSkeMo, Panel):  # class naming convention ‘CATEGORY_PT_name’

    
    
    bl_label = "Muscle panel"  # found at the top of the Panel
    bl_context = "objectmode"
    bl_idname = 'VIEW3D_PT_muscle_panel'

    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        """define the layout of the panel"""
        
            
        layout = self.layout
        scene = context.scene
        muskemo = scene.muskemo
        

        from .selected_objects_panel_row_func import CreateSelectedObjRow

        CreateSelectedObjRow('MUSCLE', layout)
        CreateSelectedObjRow('BODY', layout)

             
        row = self.layout.row()
        split = row.split(factor=1/2)
        split.label(text = "Muscle Name")
        split.prop(muskemo, "musclename", text = "")
        
        row = self.layout.row()
        row.operator("muscle.create_new_muscle", text="Create new muscle")

        row = self.layout.row()
        row.operator("muscle.add_muscle_point", text="Add muscle point")
        
        self.layout.row()
        self.layout.row()
        
        row = self.layout.row()
        row.prop(muskemo, "insert_point_after")
        row.operator("muscle.insert_muscle_point", text="Insert muscle point")
        
        self.layout.row()
        row = self.layout.row()
       
        row.prop(muskemo, "muscle_visualization_radius")
        row.operator("muscle.update_muscle_viz_radius", text = "Update visualization radius")

        
        row = self.layout.row()
        row.operator("muscle.add_live_length_viewer", text = "View length in realtime")

        row = self.layout.row()
        split = row.split(factor=1/2)
        split.label(text = "Muscle Collection")
        split.prop(muskemo, "muscle_collection", text = "")

         # Toggle button
        layout.prop(muskemo, "show_muscle_tooltips", text="Show Muscle Tooltips")

        if muskemo.show_muscle_tooltips:
            box = layout.box()
            
            
            row  = box.row()
            row.label(text = 'Shift + right click moves the 3D cursor to your mouse location')
            row  = box.row()
            row.label(text ='Muscle points are added at the 3D cursor location')
            row  = box.row()
            row.label(text = 'You must select a body to parent the muscle point to')
            row  = box.row()
            row.label(text = 'Points can be moved in edit mode (select muscle and hit TAB)')



        
class VIEW3D_PT_wrap_subpanel(VIEW3D_PT_MuSkeMo,Panel):  # class naming convention ‘CATEGORY_PT_name’
    #This panel inherits from the class VIEW3D_PT_MuSkeMo


    bl_idname = 'VIEW3D_PT_wrap_subpanel'
    bl_label = "Wrapping"  # found at the top of the Panel
    bl_context = "objectmode"
    bl_parent_id = "VIEW3D_PT_muscle_panel"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context): 
    
        layout = self.layout
        scene = context.scene
        muskemo = scene.muskemo

        from .selected_objects_panel_row_func import CreateSelectedObjRow

        CreateSelectedObjRow('WRAP', layout)
        CreateSelectedObjRow('BODY', layout)
        CreateSelectedObjRow('MUSCLE', layout)

        row = self.layout.row()

        

        row = self.layout.row()
        split = row.split(factor = 1/2)
        split.label(text = 'Desired Geometry name')
        split.prop(muskemo, "wrap_geom_name", text = "")

        row = self.layout.row()
        split = row.split(factor = 1/2)
        split.label(text = 'Desired Geometry type')
        split.prop(muskemo, "wrap_geom_type", text = "")
        
        
        row = self.layout.row()
        row.operator("muscle.create_wrapping_geometry", text="Create wrapping geometry")

        row = self.layout.row()
        row = self.layout.row()
        row = self.layout.row()
        row.operator("muscle.wrapping_geometry_from_geom_primitive", text="Create wrapping geometry from fitted objects")
        
        row = self.layout.row()
        
        row = self.layout.row()
        row.operator("muscle.assign_wrap_parent_body", text="Assign parent body")
        row.operator("muscle.clear_wrap_parent_body", text="Clear parent body")

        row = self.layout.row()
        row.operator("muscle.assign_wrapping", text="Assign muscle wrap")
        row.operator("muscle.clear_wrapping", text="Clear muscle wrap")


        row = self.layout.row()
       

        row = self.layout.row()
        split = row.split(factor=1/2)
        split.label(text = "Wrap Geometry Collection")
        split.prop(muskemo, "wrap_geom_collection", text = "")


class VIEW3D_PT_moment_arm_subpanel(VIEW3D_PT_MuSkeMo,Panel):  # class naming convention ‘CATEGORY_PT_name’
    #This panel inherits from the class VIEW3D_PT_MuSkeMo

    bl_idname = 'VIEW3D_PT_moment_arm_subpanel'
    bl_label = "Moment arms"  # found at the top of the Panel
    bl_context = "objectmode"
    bl_parent_id = "VIEW3D_PT_muscle_panel"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context): 
    
        layout = self.layout
        scene = context.scene
        muskemo = scene.muskemo

        row = self.layout.row()
        from .selected_objects_panel_row_func import CreateSelectedObjRow

        CreateSelectedObjRow('MUSCLE', layout)
        CreateSelectedObjRow('JOINT', layout)
        #row.operator("muscle.assign_wrapping", text="Assign wrap object")
        # row = self.layout.row()
        # split = row.split(factor = 1/2)
        # split.label(text = 'Active Joint 1')
        # split.prop(muskemo, "active_joint_1", text = "")

        row = self.layout.row()
        split = row.split(factor = 1/2)
        split.label(text = 'Joint 1 DOF')
        split.prop(muskemo, "joint_1_dof", text = "")

        row = self.layout.row()
        row.prop(muskemo, "joint_1_ranges")

        row = self.layout.row()
        row.prop(muskemo, "angle_step_size")

        row = self.layout.row()
        row.operator("muscle.single_dof_length_moment_arm",text = "Compute length & moment arm (1 DOF)")

        row = self.layout.row()
        row.prop(muskemo, "generate_plot_bool")
        row.prop(muskemo, "plot_type", text = "")


        row = self.layout.row()
        row.prop(muskemo, "export_length_and_moment_arm")

        row = self.layout.row()
        split = row.split(factor = 1/2)
        split.label(text = 'Model export directory')
        split.prop(muskemo, "model_export_directory", text = "")
        
        row = layout.row()
        row.operator("export.select_model_export_directory",text = 'Select export directory')


class VIEW3D_PT_plotting_subpanel(VIEW3D_PT_MuSkeMo,Panel):  # class naming convention ‘CATEGORY_PT_name’
    #This panel inherits from the class VIEW3D_PT_MuSkeMo

    bl_idname = 'VIEW3D_PT_plotting_subpanel'
    bl_label = "Plotting"  # found at the top of the Panel
    bl_context = "objectmode"
    bl_parent_id = "VIEW3D_PT_muscle_panel"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context): 

        layout = self.layout
        scene = context.scene
        muskemo = scene.muskemo

        from .selected_objects_panel_row_func import CreateSelectedObjRow
        CreateSelectedObjRow('MUSCLE', layout)

        
        row = self.layout.row()
        row.operator("muscle.regenerate_2d_plot", text = "(Re)generate a muscle plot")


        # Plot type
        row = layout.row()
        split = row.split(factor=1/2)
        split.label(text='Plot type')
        split.prop(muskemo, "plot_type", text="")

        # convert to degrees
        row = self.layout.row()
        row.prop(muskemo, 'convert_to_degrees')

        # Plot curve thickness
        row = layout.row()
        split = row.split(factor=1/2)
        split.label(text='Curve thickness')
        split.prop(muskemo, "plot_curve_thickness", text="")


        # X-axis limits
        row = layout.row()
        row.prop(muskemo, "xlim")
        

        # Y-axis limits
        row = layout.row()
        row.prop(muskemo, "ylim")

        # Plot lower left corner position
        row = layout.row()
        row.prop(muskemo, "plot_lower_left")

        # Plot dimensions
        row = layout.row()
        row.prop(muskemo, "plot_dimensions")

        # Font scale
        row = layout.row()
        split = row.split(factor=1/2)
        split.label(text='Font scale')
        split.prop(muskemo, "plot_font_scale", text="")

        # Tick size
        row = layout.row()
        split = row.split(factor=1/2)
        split.label(text='Tick size')
        split.prop(muskemo, "plot_tick_size", text="")

        # Axes ticks
        row = layout.row()
        row.prop(muskemo, "plot_ticknumber")

        
        

