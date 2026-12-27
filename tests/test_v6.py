"""Driver protocol, inventory and fail-closed regression coverage."""
import struct, unittest
from unittest.mock import Mock, patch
import test_v5
from asus import AsusReader, AtkTransport, request_packet, ACPI_IOCTL, IDS
from hardware import merge_inventory, HardwareReader

class FirmwareTransportTests(unittest.TestCase):
    def test_packet_and_endpoint_allowlist(self):
        self.assertEqual(struct.unpack('<IIII',request_packet('DSTS','cpu_temp')),(0x53545344,8,IDS['cpu_temp'],0))
        self.assertEqual(struct.unpack('<IIII',request_packet('DEVS','operating_mode',2)),(0x53564544,8,IDS['operating_mode'],2))
        for args in [('DEVS','cpu_temp',90),('DEVS','eco',2),('DEVS','mux',0),('DEVS','eco',True),('DSTS','nope'),('DSTS','eco',1)]:
            with self.assertRaises(ValueError):request_packet(*args)
    def test_driver_response_and_fallback(self):
        reader=AsusReader()
        with patch.object(reader.atk,'call',return_value=0x10041),patch.object(reader,'call_wmi') as wmi:
            self.assertEqual(reader.read('cpu_temp'),65);wmi.assert_not_called()
            self.assertEqual(reader.diagnostics()['endpoints']['cpu_temp']['provider'],'ATKACPI')
        with patch.object(reader.atk,'call',return_value=0xffffffff),patch.object(reader,'call_wmi',return_value=0x10002):
            self.assertEqual(reader.read('operating_mode'),2)
            self.assertEqual(reader.providers['operating_mode'],'WMI')
    def test_write_does_not_retry_another_interface(self):
        reader=AsusReader();reader.providers['operating_mode']='WMI'
        with patch.object(reader,'call_wmi',return_value=None),patch.object(reader.atk,'call') as atk:
            with self.assertRaises(ValueError):reader.set_verified('operating_mode',2)
            atk.assert_not_called()
    def test_wmi_result_field(self):
        reader=AsusReader();reader.device=Mock()
        result=reader.device.ExecMethod_.return_value
        result.Properties_.Item.side_effect=lambda name: Mock(Value=1) if name=='result' else Mock(Value=None)
        self.assertEqual(reader.call_wmi('DEVS','operating_mode',2),1)
    def test_unknown_mode_not_invented(self):
        reader=AsusReader()
        with patch.object(reader,'connect',return_value=True),patch.object(reader,'read',side_effect=lambda k:{'eco':0,'cpu_fan':0}.get(k)):
            s=reader.snapshot();self.assertIsNone(s['gpu_mode']);self.assertEqual(s['cpu_fan_rpm'],0)

class InventoryTests(unittest.TestCase):
    def test_detect_second_adapter_without_dxgi(self):
        intel={'id':'i','vendor':'Intel','name':'Intel(R) UHD Graphics','kind':'integrated'}
        rows=[{'Name':'Intel(R) UHD Graphics','PNPDeviceID':'PCI\\VEN_8086&DEV_1'}, {'Name':'NVIDIA GeForce RTX 4060 Laptop GPU','PNPDeviceID':'PCI\\VEN_10DE&DEV_2','ConfigManagerErrorCode':22}]
        result=merge_inventory([intel],rows)
        self.assertEqual(len(result),2);self.assertEqual(result[1]['kind'],'discrete')
        self.assertIsNone(result[1]['temp']);self.assertIn('disabled',result[1]['source'])
        self.assertNotIn('PCI', result[1]['id'])
    def test_hidden_previous_adapter_keeps_identity_not_telemetry(self):
        d={'id':'d','name':'RTX 4060','vendor':'NVIDIA','kind':'discrete','usage':22,'temp':61,'used_mib':1000,'total_mib':8192}
        result=merge_inventory([],[],[d])
        self.assertEqual(result[0]['total_mib'],8192);self.assertIsNone(result[0]['usage']);self.assertIsNone(result[0]['temp']);self.assertIsNone(result[0]['used_mib'])

if __name__=='__main__':unittest.main()
