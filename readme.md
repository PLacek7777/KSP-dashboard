# Connecting back and frontend
There are 4 types of calls made betwen Space Command Center (scc) and the backend.

### Constatnt telemetry *(back -> scc)*
Sending telemetry data 
``` json
{
    "contains": "ticktele",

    "alt": current altidiute,
    "ias": indicated air speed,
    "vs": vertical assent rate,
    "q": dinamic presure,
    "ap": apoapsis,
    "pe": periapsis
}
```
### Events *(back <=> scc)*
Sending on event (turn on sas, stage, change vessel, ...) 
``` json
{
    "contains": "event",

    "event": event name,
    "args": arguments
}
```
### Alerts *(back -> scc)*
Sending on alert (engine failure, low O2, ...) 
``` json
{
    "contains": "alert",

    "alert": alert name,
    "args": arguments
}
```
### General information *(back -> scc)*
Sending mission info (active vessel, space center, list of vessels, ...) can be pulled with "getInfo" 
``` json
{
    "contains": "info",

    "activeV": active vessel,
    "vessels": list of all vessels 
}
```
### Get request *(scc -> back)*
Information request
``` json
{
    "contains": "getInfo"
}
```