"use client";

import InfoserversbotModelosAdminCore
  from "./infoserversbot-modelos-admin-core";

import InfoserversbotModelosLote
  from "./infoserversbot-modelos-lote";


type ApiCall = (
  path: string,
  method?: string,
  body?: unknown
) => Promise<any>;


export default function
InfoserversbotModelosAdmin({
  call
}: {
  call: ApiCall
}) {

  return (
    <div className="space-y-6">

      <InfoserversbotModelosLote
        call={call}
      />

      <InfoserversbotModelosAdminCore
        call={call}
      />

    </div>
  );
}
