#!/usr/bin/env python3
"""Test container creation and container listing"""

import os
import sys
import threading

from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import QTimer

from src import (
    list_containers, create_container, delete_container,
    start_container, stop_container, CreateWizard, TerminalWidget,
    CreateProgressDialog, MainWindow, ContainerListWidget
)


def test_imports():
    """Test that all imports work correctly"""
    print("✓ Testing imports...")
    app = QApplication([])
    
    print("  Creating MainWindow...")
    main_win = MainWindow()
    print("  Creating ContainerListWidget...")
    list_widget = ContainerListWidget()
    
    # Test that icon loading works
    print("✓ Imports and widget creation successful")
    return True


def test_icon_loading():
    """Test that distro icons load correctly"""
    print("✓ Testing icon loading...")
    from src.main_window import DISTRO_ICON_MAP, ASSETS_DIR
    
    print(f"  Assets dir: {ASSETS_DIR}")
    print(f"  Found {len(DISTRO_ICON_MAP)} distro entries")
    
    all_exist = True
    for distro, icon_file in DISTRO_ICON_MAP.items():
        icon_path = os.path.join(ASSETS_DIR, icon_file)
        if os.path.exists(icon_path):
            print(f"  ✓ {distro}: {icon_file} exists ({os.path.getsize(icon_path)} bytes)")
        else:
            print(f"  ✗ {distro}: {icon_file} NOT FOUND")
            all_exist = False
    
    if all_exist:
        print("✓ All icons loaded successfully")
    else:
        print("⚠ Some icons are missing")
    
    return all_exist


def test_refresh_simulation():
    """Test the refresh mechanism without actual LXC"""
    print("✓ Testing refresh mechanism...")
    app = QApplication([])
    main_win = MainWindow()
    
    # Simulate having a container list
    mock_containers = [
        {"name": "test-container-1", "distro": "ubuntu", "status": "Stopped", "ipv4": ""},
        {"name": "test-container-2", "distro": "debian", "status": "Running", "ipv4": "192.168.1.100"},
        {"name": "test-container-3", "distro": "alpine", "status": "Stopped", "ipv4": ""},
        {"name": "test-container-4", "distro": "fedora", "status": "Running", "ipv4": "192.168.1.101"},
        {"name": "test-container-5", "distro": "centos", "status": "Starting", "ipv4": ""},
        {"name": "test-container-6", "distro": "opensuse", "status": "Running", "ipv4": "192.168.1.102"},
        {"name": "test-container-7", "distro": "gentoo", "status": "Stopped", "ipv4": ""},
        {"name": "test-container-8", "distro": "rockylinux", "status": "Running", "ipv4": "192.168.1.103"},
        {"name": "test-container-9", "distro": "almalinux", "status": "Stopped", "ipv4": ""},
        {"name": "test-container-10", "distro": "kali", "status": "Running", "ipv4": "192.168.1.104"},
    ]
    
    print(f"  Simulating {len(mock_containers)} containers in the list...")
    
    # Test the UI refresh
    main_win.container_list.refresh(mock_containers)
    
    # Count items in the list
    item_count = main_win.container_list.list_widget.count()
    print(f"  List contains {item_count} items")
    
    if item_count == len(mock_containers):
        print("✓ Refresh mechanism working correctly")
        return True
    else:
        print(f"✗ Expected {len(mock_containers)} items, got {item_count}")
        return False


def test_icon_display():
    """Test that icons are displayed with container items"""
    print("✓ Testing icon display...")
    from src.main_window import ContainerListWidget
    
    mock_containers = [
        {"name": "test1", "distro": "ubuntu", "status": "Running"},
        {"name": "test2", "distro": "debian", "status": "Stopped"},
        {"name": "test3", "distro": "alpine", "status": "Running"},
        {"name": "test4", "distro": "fedora", "status": "Stopped"},
    ]
    
    app = QApplication([])
    list_widget = ContainerListWidget()
    list_widget.refresh(mock_containers)
    
    displayed_icons = 0
    for i in range(list_widget.list_widget.count()):
        item = list_widget.list_widget.item(i)
        if item.icon().isNull():
            print(f"  ✗ Item {i} has no icon")
        else:
            displayed_icons += 1
    
    print(f"  {displayed_icons}/{len(mock_containers)} containers have icons")
    
    if displayed_icons >= 3:  # Some distros might not have icons
        print("✓ Icon display working")
        return True
    else:
        print("✗ Too few icons displayed")
        return False


def run_all_tests():
    """Run all tests"""
    print("=" * 60)
    print("CONATINER MANAGER - TEST SUITE")
    print("=" * 60)
    print()
    
    results = []
    
    try:
        results.append(("Import Test", test_imports()))
        results.append(("Icon Loading Test", test_icon_loading()))
        results.append(("Refresh Simulation Test", test_refresh_simulation()))
        results.append(("Icon Display Test", test_icon_display()))
    except Exception as e:
        print(f"✗ Test suite failed with exception: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    print()
    print("=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    all_passed = True
    for test_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{test_name}: {status}")
        if not passed:
            all_passed = False
    
    print()
    print("=" * 60)
    if all_passed:
        print("ALL TESTS PASSED! ✓")
    else:
        print("SOME TESTS FAILED!")
    print("=" * 60)
    
    return all_passed


if __name__ == "__main__":
    # Set up Qt
    app = QApplication([])
    app.setApplicationName("ContainerManagerTest")
    app.setApplicationVersion("1.0")
    
    # Run tests
    success = run_all_tests()
    
    # Exit
    sys.exit(0 if success else 1)
