// Cat Desktop Robot — exterior enclosure
// Parametric OpenSCAD model | units: mm
// Target envelope: 50 W x 58 H x 25 D
// Display module OD: 30 x 30; visible aperture: 27 x 27
// Shell exterior only. No PCB/battery/speaker internal layout.
// Render parts by changing PART: assembly/front_shell/rear_shell/ear_insert_L/ear_insert_R/button/rear_trim

$fn=24;
PART="assembly";

// ---------- Master dimensions ----------
W=50;
D=25;
BODY_H=45;
BODY_Y=23.5;             // body lower edge ~= 1 mm
ZC=D/2;
SPLIT_Z=12.5;
WALL=2.0;
FRONT_SKIN=2.2;
BACK_SKIN=2.2;

// Soft body radii: larger X/Y radii soften corners; Z radius creates front/back fullness.
BODY_RX=7.2;
BODY_RY=7.0;
BODY_RZ=5.4;

// Screen geometry
SCREEN_CY=23.0;
SCREEN_VISIBLE=27.0;
SCREEN_MODULE=30.0;
SCREEN_OPEN_R=3.7;
SCREEN_POCKET_R=4.5;
FLEX_W=8.0;
FLEX_H=3.0;

// External controls / ports
BUTTON_YS=[17.0,29.0];
BUTTON_Z=12.5;
BUTTON_BORE_D=7.1;
MIC_D=1.35;
MIC_X=5.2;
USB_W=9.2;
USB_H=3.5;

// Ear placement and curvature controls
EAR_X=14.0;
EAR_BASE_Y=43.7;
EAR_TIP_Y=56.9;

// ---------- Smooth 3D body ----------
module rounded_body(){
    translate([0,BODY_Y,ZC])
        minkowski(){
            cube([W-2*BODY_RX, BODY_H-2*BODY_RY, D-2*BODY_RZ],center=true);
            scale([BODY_RX,BODY_RY,BODY_RZ]) sphere(r=1);
        }
}

// True volumetric tapered ears. Each station changes X width and Z depth;
// the loft narrows in both axes toward a softly rounded tip (not an extruded prism).
module cat_ear(x){
    translate([x,0,0])
        hull(){
            translate([0,43.5,ZC]) scale([5.7,2.4,8.9]) sphere(r=1);
            translate([0,46.0,ZC]) scale([5.1,2.25,8.0]) sphere(r=1);
            translate([0,49.0,ZC]) scale([4.0,2.0,6.2]) sphere(r=1);
            translate([0,52.0,ZC]) scale([2.7,1.7,4.4]) sphere(r=1);
            translate([0,55.0,ZC]) scale([1.3,1.2,2.35]) sphere(r=1);
            translate([0,58.6,ZC]) scale([0.32,0.42,0.7]) sphere(r=1);
        }
}
module outer_form(){
    union(){
        rounded_body();
        cat_ear(-EAR_X);
        cat_ear(EAR_X);
    }
}

// General cavity only: this sets wall thickness; it does not place electronics.
// The ears remain mostly solid to preserve their sculpted exterior.
module body_cavity(){
    translate([0,BODY_Y,ZC])
        minkowski(){
            cube([W-2*(BODY_RX+WALL),
                  BODY_H-2*(BODY_RY+WALL),
                  D-2*(BODY_RZ+WALL)],center=true);
            scale([BODY_RX,BODY_RY,BODY_RZ]) sphere(r=1);
        }
}

module rr2d(w,h,r){
    offset(r=r) square([w-2*r,h-2*r],center=true);
}

// 27x27 visible display opening; 30x30 module locating counterbore behind it.
// Flex-cable relief is behind the lower edge and is not visible from the front.
module screen_opening(){
    translate([0,SCREEN_CY,-0.30])
        linear_extrude(height=FRONT_SKIN+0.65)
            rr2d(SCREEN_VISIBLE,SCREEN_VISIBLE,SCREEN_OPEN_R);

    translate([0,SCREEN_CY,FRONT_SKIN-0.05])
        linear_extrude(height=1.25)
            rr2d(SCREEN_MODULE+0.35,SCREEN_MODULE+0.35,SCREEN_POCKET_R);

    translate([0,SCREEN_CY-SCREEN_MODULE/2-1.0,FRONT_SKIN+0.3])
        cube([FLEX_W,FLEX_H,3.0],center=true);
}

// Pink ear inserts are separate convex 3D pieces. Their cross-section and
// depth change along the ear to follow the sloping front surface.
module pink_ear_insert(x){
    translate([x,0,0])
        hull(){
            translate([0,44.9,3.05]) scale([3.55,1.00,0.55]) sphere(r=1);
            translate([0,47.5,4.10]) scale([3.20,1.00,0.65]) sphere(r=1);
            translate([0,50.0,6.00]) scale([2.35,0.90,0.68]) sphere(r=1);
            translate([0,52.0,8.10]) scale([1.10,0.70,0.48]) sphere(r=1);
        }
}

module side_button_holes(){
    for(y=BUTTON_YS){
        // Rounded 11.95 mm square seat for the 11.7 mm button base.
        translate([W/2-1.65,y,BUTTON_Z])
            rotate([0,90,0])
                linear_extrude(height=1.75)
                    rr2d(11.95,11.95,1.25);
        // Circular actuator clearance through the remaining side wall.
        translate([W/2-0.1,y,BUTTON_Z])
            rotate([0,90,0]) cylinder(h=5.0,d=BUTTON_BORE_D,center=true);
    }
}

module microphone_holes(){
    for(x=[-MIC_X,MIC_X])
        translate([x,43.0,-0.15])
            cylinder(h=FRONT_SKIN+0.8,d=MIC_D);
}

module type_c_opening(){
    // Lower rear edge port clearance; final fit should be checked against the actual receptacle.
    translate([0,1.0,D-2.0])
        cube([USB_W,5.0,USB_H],center=true);
}

module rear_cosmetic_recess(){
    // Rounded inset panel inspired by the supplied rear view; cosmetic only.
    translate([0,22.0,D-0.65])
        linear_extrude(height=0.9) rr2d(35.0,32.0,4.5);
    translate([0,5.3,D-0.55])
        linear_extrude(height=0.75) rr2d(27.5,7.0,1.7);
}

module front_half(){
    intersection(){
        outer_form();
        translate([-60,-10,-1]) cube([120,100,SPLIT_Z+1]);
    }
}
module rear_half(){
    intersection(){
        outer_form();
        translate([-60,-10,SPLIT_Z]) cube([120,100,D-SPLIT_Z+1]);
    }
}

module front_shell(){
    difference(){
        front_half();
        body_cavity();
        screen_opening();
        for(x=[-EAR_X,EAR_X]) pink_ear_insert(x);
        side_button_holes();
        microphone_holes();
        type_c_opening();
    }
}

module rear_shell(){
    difference(){
        rear_half();
        body_cavity();
        side_button_holes();
        type_c_opening();
        rear_cosmetic_recess();
    }
}

// Reference button cap: base 11.7 square x 3.3 thick; round cap Ø6.6 x 4.3 projection.
module button(){
    union(){
        cube([3.3,11.7,11.7],center=true);
        translate([3.8,0,0])
            rotate([0,90,0]) cylinder(h=4.3,d=6.6,center=true);
    }
}

// Cosmetic rear inset insert, separate print.
module rear_trim(){
    linear_extrude(height=1.0) rr2d(34.4,31.4,4.2);
}

module assembly(){
    color("ivory") front_shell();
    color("white") rear_shell();
    color("lightpink") pink_ear_insert(-EAR_X);
    color("lightpink") pink_ear_insert(EAR_X);
    color("white")
        for(y=BUTTON_YS)
            translate([W/2-1.65,y,BUTTON_Z]) button();
}

if(PART=="front_shell") front_shell();
else if(PART=="rear_shell") rear_shell();
else if(PART=="ear_insert_L") pink_ear_insert(-EAR_X);
else if(PART=="ear_insert_R") pink_ear_insert(EAR_X);
else if(PART=="button") button();
else if(PART=="rear_trim") rear_trim();
else assembly();
