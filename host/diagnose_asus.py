"""Local read-only ASUS diagnostic. No credentials, hostname, serial or writes."""
from __future__ import annotations
import json,os,platform
from pathlib import Path
from asus import AsusReader,error_kind
from hardware import dxgi_adapters,nvidia_path

def inspect():
    result={'diagnostic_version':2,'windows':platform.release(),'asus':{}}
    if os.name!='nt':
        result['error']='Run this on the Windows laptop';return result
    import pythoncom,win32com.client
    pythoncom.CoInitialize();reader=None
    try:
        try:locator=win32com.client.Dispatch('WbemScripting.SWbemLocator')
        except Exception as exc:
            locator=None;result['wmi_locator']=error_kind(exc)
        reader=AsusReader(locator)
        if locator:
            try:
                svc=locator.ConnectServer('.','root\\cimv2')
                for item in svc.ExecQuery('SELECT Manufacturer,Model FROM Win32_ComputerSystem'):
                    result['model']=str(item.Properties_.Item('Model').Value)[:100]
                    result['manufacturer']=str(item.Properties_.Item('Manufacturer').Value)[:100];break
                drivers=[]
                for item in svc.ExecQuery("SELECT DeviceName,DriverVersion FROM Win32_PnPSignedDriver WHERE DeviceName LIKE '%ASUS System Control Interface%'"):
                    drivers.append({'name':str(item.Properties_.Item('DeviceName').Value)[:100],
                                    'version':str(item.Properties_.Item('DriverVersion').Value)[:40]})
                result['asus_driver']=drivers
            except Exception as exc:result['driver_inventory']=error_kind(exc)
        result['asus']=reader.snapshot()
        # Independent read-only probe of both providers on three essential endpoints.
        checks={}
        for key in ('operating_mode','cpu_temp','eco','mux','cpu_fan'):
            checks[key]={}
            for name,call in [('ATKACPI',reader.atk.call),('WMI',reader.call_wmi)]:
                raw=call('DSTS',key)
                checks[key][name]=f'0x{raw:08X}' if raw is not None else None
        result['direct_checks']=checks
        result['transport_status']={'atkacpi':reader.atk.status,'wmi':reader.wmi_status}
        # No PnP instance IDs or serials in the shareable report.
        try: result['dxgi']=[{'name':a['name'],'kind':a['kind'],'vram_mib':a.get('total_mib')} for a in dxgi_adapters()]
        except Exception as exc:result['dxgi_error']=error_kind(exc)
        result['nvidia_utility_detected']=bool(nvidia_path())
        if locator:
            try:
                svc=locator.ConnectServer('.','root\\cimv2')
                result['display_inventory']=[{'name':str(item.Properties_.Item('Name').Value)[:100],'status':item.Properties_.Item('ConfigManagerErrorCode').Value} for item in svc.ExecQuery("SELECT Name,ConfigManagerErrorCode FROM Win32_PnPEntity WHERE PNPClass='Display'")]
                result['installed_display_drivers']=[str(item.Properties_.Item('DeviceName').Value)[:100] for item in svc.ExecQuery("SELECT DeviceName FROM Win32_PnPSignedDriver WHERE DeviceClass='DISPLAY'")]
            except Exception as exc:result['display_inventory_error']=error_kind(exc)
        return result
    finally:
        if reader:reader.close()
        pythoncom.CoUninitialize()

if __name__=='__main__':
    report=inspect()
    path=Path.cwd()/'ASUS-diagnostic.json'
    path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(report,indent=2,ensure_ascii=False))
    print('\nSaved:',path,'\nYou can share this report. It contains no pairing token, device serial, or private filenames.')
