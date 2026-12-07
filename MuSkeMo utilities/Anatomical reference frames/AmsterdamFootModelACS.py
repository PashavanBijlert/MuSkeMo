## This script generates the frames for the Amsterdam foot model (Schallig et al. 2022;  https://doi.org/10.1186/s13047-022-00543-6)
## The script assumes you have created and positioned landmarks following the definitions in that paper.
## The objects should be named according to their abbreviations in that paper, e.g. 'MM' (= medial malleolus).
## See below which markers you will need to place.

import bpy
from mathutils import (Matrix, Vector)
import os



## get landmarks - assumes these already exist! If you haven't placed these yet, create and place these markers on the correct anatomical locations!
markernames = ['TT', 'FH', 'MM', 'LM', 'ASHN', 'LSHN', 'CALP', 'CALD', 'ST', 'PT', 'BM5', 'HM5', 'BM1', 'HM1', 'BM2', 'HM2', 'HLX', 'NAV'] 

##Vector of world position
TT, FH, MM, LM, ASHN, LSHN, CALP, CALD, ST, PT, BM5, HM5, BM1, HM1, BM2, HM2, HLX, NAV = [bpy.data.objects[name].matrix_world.translation for name in markernames]

#virtual marker positions
mBM12 = (BM1 + BM2)/2
mBM25 = (BM2 + BM5)/2
mHM12 = (HM1 + HM2)/2
mHM25 = (HM2 + HM5)/2


parent_frames_to_bodies = False


### import scripts and functions we will need from MuSkeMo's scripts folder
from MuSkeMo.scripts.create_frame_func import create_frame #this imports the create_frame function from the scripts folder in MuSkeMo's installation dir
size = 0.1 #frame axes size, default

### Shank frame

origin = (LM + MM)/2

# Temporary plane normal
normal = (LM - origin).cross(FH - origin).normalized()

# Project TT onto plane
TT_proj = TT - (TT - LM).project(normal)

y_axis = (TT_proj - origin).normalized()
x_axis = y_axis.cross(LM - origin).normalized()
z_axis = x_axis.cross(y_axis).normalized()


#explicitly construct the orientation matrix
gRb = Matrix((
    (x_axis.x, y_axis.x, z_axis.x),
    (x_axis.y, y_axis.y, z_axis.y),
    (x_axis.z, y_axis.z, z_axis.z)
)) #local to global rotation matrix

frame_name = 'shank_frame_r'


create_frame(name = frame_name,
            size = size,
            pos_in_global = origin,
            gRb = gRb,
            parent_body = 'shank_r' if parent_frames_to_bodies else 'not_assigned',  #can also comment this out for an unparented frame
            )

### Hindfoot
origin = (CALD + CALP)/2

x_axis  = ((ST + PT)/2 -origin).normalized()
z_axis = (x_axis.cross(CALP-CALD)).normalized()
y_axis = (z_axis.cross(x_axis)).normalized()

#explicitly construct the orientation matrix
gRb = Matrix((
    (x_axis.x, y_axis.x, z_axis.x),
    (x_axis.y, y_axis.y, z_axis.y),
    (x_axis.z, y_axis.z, z_axis.z)
)) #local to global rotation matrix

frame_name = 'hindfoot_frame_r'


create_frame(name = frame_name,
            size = size,
            pos_in_global = origin,
            gRb = gRb,
            parent_body = 'hindfoot_r' if parent_frames_to_bodies else 'not_assigned',  #can also comment this out for an unparented frame
            )
            
##alternative: you can use MuSkeMo's frame creation panel to create this. 
#create an origin marker that represents CALD + CALP /2 (select them both, press Shift+S, and press 'cursor to selected'. Then create a landmark there.
# same for x dir marker representing ST + PT/2. 
# Set the panel to x - ytemp mode. origin and x-start are the same marker. x dir marker is the x-end marker.
# ytemp dir is CALP.


### Midfoot (x - ztemp)

origin = (NAV + BM5)/2

x_axis  = (BM2 -origin).normalized()

y_axis = ((BM5-NAV).cross(BM2-NAV)).normalized()

z_axis = (x_axis.cross(y_axis)).normalized()

#explicitly construct the orientation matrix
gRb = Matrix((
    (x_axis.x, y_axis.x, z_axis.x),
    (x_axis.y, y_axis.y, z_axis.y),
    (x_axis.z, y_axis.z, z_axis.z)
)) #local to global rotation matrix

frame_name = 'midfoot_frame_r'


create_frame(name = frame_name,
            size = size,
            pos_in_global = origin,
            gRb = gRb,
            parent_body = 'midfoot_r' if parent_frames_to_bodies else 'not_assigned',  #can also comment this out for an unparented frame
            ) #
            
### Combined forefoot (x - ztemp)


origin = (mBM12 + mBM25)/2 
x_axis  = ((mHM12 + mHM25)/2 -origin).normalized() 
y_axis = ((mHM25-origin).cross(mHM12-origin)).normalized()
z_axis = (x_axis.cross(y_axis)).normalized()

#explicitly construct the orientation matrix
gRb = Matrix((
    (x_axis.x, y_axis.x, z_axis.x),
    (x_axis.y, y_axis.y, z_axis.y),
    (x_axis.z, y_axis.z, z_axis.z)
)) #local to global rotation matrix

frame_name = 'forefoot_frame_combined_r'


create_frame(name = frame_name,
            size = size,
            pos_in_global = origin,
            gRb = gRb,
            #parent_body = 'forefoot_r' if parent_frames_to_bodies else 'not_assigned',  #can also comment this out for an unparented frame
            ) #
            
### Medial forefoot (x - ztemp)


origin = mBM12

x_axis  = (mHM12 - origin).normalized()
y_axis = ((BM2 - BM1).cross(x_axis)).normalized()
z_axis = (x_axis.cross(y_axis)).normalized()

z_medial_forefoot = z_axis #save explicitly for Hallux frame

#explicitly construct the orientation matrix
gRb = Matrix((
    (x_axis.x, y_axis.x, z_axis.x),
    (x_axis.y, y_axis.y, z_axis.y),
    (x_axis.z, y_axis.z, z_axis.z)
)) #local to global rotation matrix

frame_name = 'forefoot_medial_frame_r'


create_frame(name = frame_name,
            size = size,
            pos_in_global = origin,
            gRb = gRb,
            parent_body = 'forefoot_medial_r' if parent_frames_to_bodies else 'not_assigned',  #can also comment this out for an unparented frame
            ) #            
            
### Lateral forefoot (x - ztemp)


origin = mBM25

x_axis  = (mHM25 - origin).normalized()
y_axis = ((BM5 - BM2).cross(x_axis)).normalized()
z_axis = (x_axis.cross(y_axis)).normalized()

#explicitly construct the orientation matrix
gRb = Matrix((
    (x_axis.x, y_axis.x, z_axis.x),
    (x_axis.y, y_axis.y, z_axis.y),
    (x_axis.z, y_axis.z, z_axis.z)
)) #local to global rotation matrix

frame_name = 'forefoot_lateral_frame_r'


create_frame(name = frame_name,
            size = size,
            pos_in_global = origin,
            gRb = gRb,
            parent_body = 'forefoot_lateral_r' if parent_frames_to_bodies else 'not_assigned',  #can also comment this out for an unparented frame
            ) #                    
            
            
### Hallux (x - ztemp)


origin = HM1

x_axis  = (HLX- origin).normalized()
y_axis = ((z_medial_forefoot).cross(x_axis)).normalized()
z_axis = (x_axis.cross(y_axis)).normalized()

#explicitly construct the orientation matrix
gRb = Matrix((
    (x_axis.x, y_axis.x, z_axis.x),
    (x_axis.y, y_axis.y, z_axis.y),
    (x_axis.z, y_axis.z, z_axis.z)
)) #local to global rotation matrix

frame_name = 'hallux_frame_r'


create_frame(name = frame_name,
            size = size,
            pos_in_global = origin,
            gRb = gRb,
            parent_body = 'hallux_r' if parent_frames_to_bodies else 'not_assigned',  #can also comment this out for an unparented frame
            ) #                            