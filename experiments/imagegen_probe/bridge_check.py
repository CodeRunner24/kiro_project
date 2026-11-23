"""Conservative rectangle contact gate; not ground truth or a physical playtest."""
import math


def valid_box(box):
    return (isinstance(box,list) and len(box)==4
            and all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in box)
            and 0<=box[0]<box[2]<=1000 and 0<=box[1]<box[3]<=1000)


def overlap_area(a,b):
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))


def check_bridge(prediction):
    result={'model_bridge_spans_river':prediction.get('bridge_spans_river'),
            'true_bridge_spans_river':False,'geometry_bridge_spans_river':False,
            'first_end_touches_land':False,'second_end_touches_land':False,
            'status':'needs_review','method':'opposite bank boxes + inner 10% bridge endpoint bands + positive-area overlap',
            'scope':'Single axis-aligned bridge/river/terrain boxes. Bank boxes are derived estimates; not segmented land or physical proof.'}
    objs=prediction.get('objects',[])
    if not isinstance(objs,list):result['reason']='objects must be an array';return result
    selected={}
    for kind in ['terrain','river','bridge']:
        matches=[o for o in objs if isinstance(o,dict) and o.get('type')==kind]
        if len(matches)!=1 or not valid_box(matches[0].get('bbox')):
            result['reason']=f'Require exactly one valid {kind} box';return result
        selected[kind]=list(matches[0]['bbox'])
    land,river,bridge=[selected[k] for k in ['terrain','river','bridge']]
    # Clip estimated river extent to the terrain rectangle.
    r=[max(land[0],river[0]),max(land[1],river[1]),min(land[2],river[2]),min(land[3],river[3])]
    if not valid_box(r) or overlap_area(bridge,r)<=0:
        result['reason']='Bridge does not intersect a valid river extent';return result
    horizontal=(bridge[2]-bridge[0]) >= (bridge[3]-bridge[1])
    if horizontal:
        band=(bridge[2]-bridge[0])*.1
        banks=[[land[0],land[1],r[0],land[3]],[r[2],land[1],land[2],land[3]]]
        ends=[[bridge[0],bridge[1],bridge[0]+band,bridge[3]],[bridge[2]-band,bridge[1],bridge[2],bridge[3]]]
        names=['left','right']
    else:
        band=(bridge[3]-bridge[1])*.1
        banks=[[land[0],land[1],land[2],r[1]],[land[0],r[3],land[2],land[3]]]
        ends=[[bridge[0],bridge[1],bridge[2],bridge[1]+band],[bridge[0],bridge[3]-band,bridge[2],bridge[3]]]
        names=['top','bottom']
    if not all(valid_box(b) for b in banks):
        result['reason']='Two nonempty opposite bank boxes could not be formed';return result
    areas=[overlap_area(end,bank) for end,bank in zip(ends,banks)]
    first,second=[area>1e-6 for area in areas]
    geometry=first and second
    result.update(status='computed_from_estimated_boxes',axis='x' if horizontal else 'y',
                  terrain_bbox=land,river_bbox=river,bridge_bbox=bridge,bank_names=names,
                  bank_boxes=banks,endpoint_boxes=ends,contact_area_normalized_units_squared=areas,
                  first_end_touches_land=first,second_end_touches_land=second,
                  geometry_bridge_spans_river=geometry,
                  true_bridge_spans_river=(prediction.get('bridge_spans_river') is True and geometry),
                  reason='Both opposite endpoints overlap land' if geometry else 'At least one endpoint has no positive-area land overlap')
    return result
