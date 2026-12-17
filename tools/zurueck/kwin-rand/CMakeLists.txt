# KWin-Erweiterung „oriole-rand“ (Paket kwin-rand-google-oriole). Muss zu jeder KWin-Version neu gebaut werden.
cmake_minimum_required(VERSION 3.20)
project(oriole-rand)

find_package(ECM 6.0.0 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})
include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

find_package(Qt6 CONFIG REQUIRED COMPONENTS Core DBus Widgets)
find_package(KWin REQUIRED COMPONENTS kwin)

kcoreaddons_add_plugin(oriole-rand INSTALL_NAMESPACE "kwin/plugins")
target_sources(oriole-rand PRIVATE main.cpp rand.cpp)
target_link_libraries(oriole-rand PRIVATE KWin::kwin Qt6::DBus)
