import json
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from implementation import UserService, TeamService, ProjectBoardService

SERVICES = {'users': UserService(), 'teams': TeamService(), 'boards': ProjectBoardService()}
@csrf_exempt
def health(request):
    return JsonResponse({'service':'FactWise Project Planner API','status':'ok','api_pattern':'/api/<users|teams|boards>/<action>/'})
@csrf_exempt
def api(request, resource, action):
    if request.method not in ('GET','POST','PATCH','DELETE'):
        return JsonResponse({'error':'Method not allowed'},status=405)
    if resource not in SERVICES: return JsonResponse({'error':'Unknown resource'},status=404)
    service=SERVICES[resource]
    if not hasattr(service,action) or action.startswith('_'):
        return JsonResponse({'error':'Unknown action'},status=404)
    method=getattr(service,action)
    try:
        if request.method=='GET' and action in ('list_users','list_teams'):
            result=method()
        elif request.method in ('POST','PATCH','DELETE'):
            raw=request.body.decode('utf-8')
            if not raw: raw='{}'
            result=method(raw)
        else:
            return JsonResponse({'error':'Use GET for list actions and POST for actions accepting JSON'},status=405)
        return HttpResponse(result,content_type='application/json; charset=utf-8')
    except (ValueError, KeyError) as exc:
        return JsonResponse({'error':str(exc)},status=400)
    except Exception:
        return JsonResponse({'error':'Internal server error'},status=500)
