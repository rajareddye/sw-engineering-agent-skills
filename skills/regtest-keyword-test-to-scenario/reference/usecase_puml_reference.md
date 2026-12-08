# usecase_puml_reference
## proj_name_08

```plantuml
@startuml proj_name_08
hide footbox

box "App Layer"
  participant "core" as core
  participant "net" as domainNet
  participant "thread" as appThread
end box

box "Utilities Layer"
  participant "net" as utilNet
  participant "thread" as utilThread
  participant "thread" as poolThread
end box

box "Platform Abstraction Layer"
  participant "**sys**" as sys
end box

core -> domainNet : ProjType24()
domainNet --> core : projMember30
core --> domainNet : projMember30.downloadFile(url)
domainNet -> poolThread : ProjType81::run()
create appThread
poolThread -> appThread : start
poolThread --> domainNet
domainNet --> core : projMember31
core --> domainNet : projMember31.get()

group Retry loop
  appThread -> sys : http::Factory::projMember75(host, port)
  sys --> appThread : projMember08 / throw Exception
  appThread -> utilNet : ProjType28(projMember08)
  utilNet --> appThread : projMember32
  appThread -> utilNet : projMember32->download(url, ostream)
  utilNet -> poolThread : ProjType81::run()
  create utilThread
  poolThread -> utilThread : start
  poolThread --> utilNet
  utilNet --> appThread : projMember29
  utilThread --> sys : projMember08->sendRequest(request)
  sys --> utilThread : void / throw Exception
  utilThread --> sys : projMember08->receiveResponse()
  sys --> utilThread : response / throw Exception
  appThread -> utilNet : projMember29->get()
  utilNet --> appThread : void / throw Exception
end

domainNet --> core : void / throw Exception
@enduml

```