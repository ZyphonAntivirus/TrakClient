# TrakClient
This is a Minecraft client designed for trapping, it includes trapping tutorials and account auth, as well as cracked support.
## Info
It is coded in python, and is compiled with nukida, it is split into 2 main sections, there is a server section and a client section with the executable.
## How To Use
You need to run devserverenv.bat, this starts the web server which handles logins. you can use the following login, 
{"password":"developerpassword","username":"NewUser","CosmeticOwnedID":"0,1","Currency":"900"}. or you can create your own user which will be covered later. Minecraft is bundled with the client it will need to build first before launch. When you load in you will see a login button, you need to login with Microsoft. This is not handled by the client and is instead handled with a Minecraft mod called in game account switcher, you can find the mod at https://modrinth.com/mod/in-game-account-switcher. After you have logged in, you should be able to join servers. Certain mods that remap themseleves may not work, for example, essentials.
## Adding Your Own Account To The Launcher
The accounts inside of passworddb.json are encrypted with blowfish encrypt. If you want to look at how it works, you can see inside of accountstest.py. The key is always the password. And the iv is flaxclientinvslliosncuabjdhck. Always. You can view the CyberChef recipe here Blowfish_Decrypt({'option':'Hex','string':'developerpassword'},{'option':'Hex','string':'flaxclientinvslliosncuabjdhck'},'CBC','Hex','Raw'). 
## I want you feedback
If you have any suggestions, things you like or dislike about the client or anything like that make a issue on this repo and I can add it.
