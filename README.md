
<img width="1678" height="1049" alt="scree" src="https://github.com/user-attachments/assets/a5a40bae-d41e-45ee-bf53-a2bde963a383" />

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

<img width="1125" height="754" alt="Screenshot 2026-12-24 115314" src="https://github.com/user-attachments/assets/df7155d1-2a07-4786-9e4b-a643a97dc7e0" />

## Performance

<img width="1322" height="285" alt="Screenshot 2026-12-24 115419" src="https://github.com/user-attachments/assets/becb02d7-e77a-4938-b09f-6a1ea2ef0ee7" />


