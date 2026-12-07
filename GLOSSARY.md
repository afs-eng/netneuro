# NetNeuro — vocabulário do domínio

Termos compartilhados pelo projeto integral. Os comportamentos pendentes estão em `docs/architecture.md`.

## Linguagem

**Paciente menor de idade**: pessoa com menos de 18 anos que recebe atendimento online, com cadastro assistencial próprio e vínculo com **Responsável**. Seu cadastro não implica conta de login própria.

**Responsável**: pessoa cadastrada separadamente do **Paciente menor de idade**, associada a ele por **Vínculo de responsabilidade**. Não é automaticamente o paciente ou alguém com acesso irrestrito aos registros clínicos.

**Vínculo de responsabilidade**: relação entre **Responsável** e **Paciente menor de idade**, distinta do **Vínculo profissional–paciente**. Verificação, permissões e ciclo de validade ainda precisam ser definidos.

**Disponibilidade**: janela de tempo em que a profissional oferece atendimento. Não é uma **Consulta** nem uma **Reserva temporária**.

**Reserva temporária**: ocupação com prazo para tentativa de contratação de uma **Consulta**. Não comprova pagamento ou atendimento.

**Consulta**: compromisso entre paciente e profissional, com horário e condições históricas, acompanhado por estados próprios. Não equivale à sua **Evolução clínica**.

**Vínculo profissional–paciente**: relação assistencial usada para delimitar autorização clínica. Seu marco de ativação e regras de encerramento ainda dependem de decisão.

**Prontuário**: conjunto organizado de registros assistenciais sujeito a autoria, autorização e política de guarda. Não é um relatório financeiro nem um arquivo público.

**Material exclusivo da profissional**: registro técnico de acesso restrito que não se confunde com o **Prontuário** disponibilizável ao paciente ou representante legal, como protocolos de testes. Não é uma classificação automática para toda **Evolução clínica**.

**Autorização de atendimento**: manifestação escrita do responsável legitimado para o acompanhamento do **Paciente menor de idade**, com finalidade e escopo definidos. Não equivale a consentimento genérico para todos os usos de dados.

**Evolução clínica**: registro profissional do acompanhamento, associado ao **Vínculo profissional–paciente** e, quando aplicável, à **Consulta**.

**Documento clínico**: documento elaborado e revisado sob responsabilidade profissional, com finalidade e destinatário definidos. Não se confunde com a **Evolução clínica** ou com nota fiscal.

**Relatório operacional**: visão de consultas e indicadores de operação/financeiro, sem conteúdo do **Prontuário** por padrão.

**Fechamento mensal**: apuração dos valores e condições de remuneração em determinada competência. A relação entre competência assistencial, nota e pagamento está pendente.

**Repasse**: transferência da remuneração à profissional, condicionada às regras aprovadas. Nota aprovada ou **Fechamento mensal** não comprovam transferência efetiva.
