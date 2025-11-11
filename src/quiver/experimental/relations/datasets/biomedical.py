"""
Sample biomedical knowledge graph dataset.

Contains realistic (but simplified) data for:
- Genes (from HGNC/GenBank)
- Proteins (from UniProt)
- Diseases (from Disease Ontology)
- Drugs (from DrugBank)
- Biological Processes (from Gene Ontology)

Data is based on real biomedical relationships but simplified for demonstration.
"""

from typing import Dict, Set
from quiver.core.types import DataType
from quiver.experimental.relations.backends.memory import InMemoryRelationalMorphism
from quiver.experimental.relations.morphism import Cardinality
from quiver.experimental.relations.olog import RelationalOlog


def create_biomedical_dataset() -> Dict[str, Dict]:
    """
    Create sample biomedical dataset with realistic relationships.

    Returns:
        Dictionary with:
        - types: {type_name: {id: properties}}
        - relations: {relation_name: [(source, target)]}
    """

    # Genes (simplified from real human genes)
    genes = {
        "BRCA1": {
            "symbol": "BRCA1",
            "name": "BRCA1 DNA repair associated",
            "chromosome": "17",
            "function": "DNA repair, tumor suppressor"
        },
        "BRCA2": {
            "symbol": "BRCA2",
            "name": "BRCA2 DNA repair associated",
            "chromosome": "13",
            "function": "DNA repair, tumor suppressor"
        },
        "TP53": {
            "symbol": "TP53",
            "name": "Tumor protein p53",
            "chromosome": "17",
            "function": "Tumor suppressor, cell cycle regulation"
        },
        "EGFR": {
            "symbol": "EGFR",
            "name": "Epidermal growth factor receptor",
            "chromosome": "7",
            "function": "Growth factor signaling"
        },
        "KRAS": {
            "symbol": "KRAS",
            "name": "KRAS proto-oncogene",
            "chromosome": "12",
            "function": "Cell proliferation signaling"
        },
        "PTEN": {
            "symbol": "PTEN",
            "name": "Phosphatase and tensin homolog",
            "chromosome": "10",
            "function": "Tumor suppressor, PI3K pathway"
        },
    }

    # Proteins (from UniProt)
    proteins = {
        "BRCA1_protein": {
            "uniprot_id": "P38398",
            "name": "Breast cancer type 1 susceptibility protein",
            "function": "E3 ubiquitin ligase"
        },
        "BRCA2_protein": {
            "uniprot_id": "P51587",
            "name": "Breast cancer type 2 susceptibility protein",
            "function": "DNA repair protein"
        },
        "P53_protein": {
            "uniprot_id": "P04637",
            "name": "Cellular tumor antigen p53",
            "function": "Transcription factor"
        },
        "EGFR_protein": {
            "uniprot_id": "P00533",
            "name": "Epidermal growth factor receptor",
            "function": "Receptor tyrosine kinase"
        },
        "KRAS_protein": {
            "uniprot_id": "P01116",
            "name": "GTPase KRas",
            "function": "Small GTPase"
        },
        "PTEN_protein": {
            "uniprot_id": "P60484",
            "name": "Phosphatidylinositol 3,4,5-trisphosphate 3-phosphatase",
            "function": "Lipid phosphatase"
        },
    }

    # Diseases (from Disease Ontology)
    diseases = {
        "breast_cancer": {
            "doid": "DOID:1612",
            "name": "Breast carcinoma",
            "category": "Cancer"
        },
        "ovarian_cancer": {
            "doid": "DOID:2394",
            "name": "Ovarian carcinoma",
            "category": "Cancer"
        },
        "lung_cancer": {
            "doid": "DOID:1324",
            "name": "Lung carcinoma",
            "category": "Cancer"
        },
        "colorectal_cancer": {
            "doid": "DOID:9256",
            "name": "Colorectal carcinoma",
            "category": "Cancer"
        },
        "glioblastoma": {
            "doid": "DOID:3068",
            "name": "Glioblastoma",
            "category": "Brain cancer"
        },
        "prostate_cancer": {
            "doid": "DOID:10283",
            "name": "Prostate carcinoma",
            "category": "Cancer"
        },
    }

    # Drugs (from DrugBank)
    drugs = {
        "olaparib": {
            "drugbank_id": "DB09074",
            "name": "Olaparib",
            "mechanism": "PARP inhibitor",
            "indication": "BRCA-mutated cancers"
        },
        "talazoparib": {
            "drugbank_id": "DB11828",
            "name": "Talazoparib",
            "mechanism": "PARP inhibitor",
            "indication": "Breast cancer"
        },
        "erlotinib": {
            "drugbank_id": "DB00530",
            "name": "Erlotinib",
            "mechanism": "EGFR inhibitor",
            "indication": "NSCLC, pancreatic cancer"
        },
        "gefitinib": {
            "drugbank_id": "DB00317",
            "name": "Gefitinib",
            "mechanism": "EGFR inhibitor",
            "indication": "NSCLC"
        },
        "cetuximab": {
            "drugbank_id": "DB00002",
            "name": "Cetuximab",
            "mechanism": "EGFR antibody",
            "indication": "Colorectal cancer, head/neck cancer"
        },
        "carboplatin": {
            "drugbank_id": "DB00958",
            "name": "Carboplatin",
            "mechanism": "DNA crosslinker",
            "indication": "Various cancers"
        },
    }

    # Biological processes (from Gene Ontology)
    processes = {
        "DNA_repair": {
            "go_id": "GO:0006281",
            "name": "DNA repair",
            "category": "Biological process"
        },
        "cell_proliferation": {
            "go_id": "GO:0008283",
            "name": "Cell population proliferation",
            "category": "Biological process"
        },
        "apoptosis": {
            "go_id": "GO:0006915",
            "name": "Apoptotic process",
            "category": "Biological process"
        },
        "signal_transduction": {
            "go_id": "GO:0007165",
            "name": "Signal transduction",
            "category": "Biological process"
        },
    }

    # Relations (based on real biomedical knowledge)
    relations = {
        # Gene → Protein (one-to-many, genes can have splice variants)
        "codes_for": [
            ("BRCA1", "BRCA1_protein"),
            ("BRCA2", "BRCA2_protein"),
            ("TP53", "P53_protein"),
            ("EGFR", "EGFR_protein"),
            ("KRAS", "KRAS_protein"),
            ("PTEN", "PTEN_protein"),
        ],

        # Protein → Disease (many-to-many, proteins involved in multiple diseases)
        "associated_with": [
            ("BRCA1_protein", "breast_cancer"),
            ("BRCA1_protein", "ovarian_cancer"),
            ("BRCA2_protein", "breast_cancer"),
            ("BRCA2_protein", "ovarian_cancer"),
            ("P53_protein", "lung_cancer"),
            ("P53_protein", "colorectal_cancer"),
            ("P53_protein", "glioblastoma"),
            ("EGFR_protein", "lung_cancer"),
            ("EGFR_protein", "glioblastoma"),
            ("KRAS_protein", "lung_cancer"),
            ("KRAS_protein", "colorectal_cancer"),
            ("PTEN_protein", "glioblastoma"),
            ("PTEN_protein", "prostate_cancer"),
        ],

        # Drug → Disease (many-to-many, drugs treat multiple diseases)
        "treats": [
            ("olaparib", "breast_cancer"),
            ("olaparib", "ovarian_cancer"),
            ("talazoparib", "breast_cancer"),
            ("erlotinib", "lung_cancer"),
            ("gefitinib", "lung_cancer"),
            ("cetuximab", "colorectal_cancer"),
            ("carboplatin", "breast_cancer"),
            ("carboplatin", "lung_cancer"),
            ("carboplatin", "ovarian_cancer"),
        ],

        # Protein → Biological Process (many-to-many)
        "participates_in": [
            ("BRCA1_protein", "DNA_repair"),
            ("BRCA1_protein", "apoptosis"),
            ("BRCA2_protein", "DNA_repair"),
            ("P53_protein", "apoptosis"),
            ("P53_protein", "DNA_repair"),
            ("EGFR_protein", "cell_proliferation"),
            ("EGFR_protein", "signal_transduction"),
            ("KRAS_protein", "cell_proliferation"),
            ("KRAS_protein", "signal_transduction"),
            ("PTEN_protein", "apoptosis"),
            ("PTEN_protein", "signal_transduction"),
        ],

        # Drug → Protein (targets)
        "targets": [
            ("olaparib", "BRCA1_protein"),
            ("olaparib", "BRCA2_protein"),
            ("talazoparib", "BRCA1_protein"),
            ("talazoparib", "BRCA2_protein"),
            ("erlotinib", "EGFR_protein"),
            ("gefitinib", "EGFR_protein"),
            ("cetuximab", "EGFR_protein"),
        ],
    }

    return {
        "types": {
            "Gene": genes,
            "Protein": proteins,
            "Disease": diseases,
            "Drug": drugs,
            "BiologicalProcess": processes,
        },
        "relations": relations,
    }


def load_biomedical_kg() -> RelationalOlog:
    """
    Load the biomedical knowledge graph as a RelationalOlog with executable relations.

    Returns:
        RelationalOlog with in-memory executable relations

    Example:
        >>> bio_kg = load_biomedical_kg()
        >>>
        >>> # Query: Gene → Protein → Disease
        >>> gene_to_disease = bio_kg.compose("codes_for", "associated_with")
        >>>
        >>> # Execute
        >>> diseases = gene_to_disease.execute("BRCA1")
        >>> print(diseases)
        >>> # {'breast_cancer', 'ovarian_cancer'}
    """

    # Create dataset
    data = create_biomedical_dataset()

    # Create olog
    bio_kg = RelationalOlog(
        "BiomedicalKG",
        description="Biomedical knowledge graph for precision medicine"
    )

    # Add types
    for type_name in data["types"].keys():
        bio_kg.add_type(type_name, dict)

    # Add relations as InMemoryRelationalMorphism instances
    # We'll add them directly to the olog's relations dict

    # codes_for: Gene → Protein (one-to-many)
    codes_for = InMemoryRelationalMorphism(
        "codes_for",
        bio_kg.types["Gene"],
        bio_kg.types["Protein"],
        relation_data={src: {tgt} for src, tgt in data["relations"]["codes_for"]},
        cardinality=Cardinality.ONE_TO_MANY,
    )
    bio_kg.relations["codes_for"] = codes_for

    # associated_with: Protein → Disease (many-to-many)
    assoc_data = {}
    for src, tgt in data["relations"]["associated_with"]:
        if src not in assoc_data:
            assoc_data[src] = set()
        assoc_data[src].add(tgt)

    associated_with = InMemoryRelationalMorphism(
        "associated_with",
        bio_kg.types["Protein"],
        bio_kg.types["Disease"],
        relation_data=assoc_data,
        cardinality=Cardinality.MANY_TO_MANY,
    )
    bio_kg.relations["associated_with"] = associated_with

    # treats: Drug → Disease (many-to-many)
    treats_data = {}
    for src, tgt in data["relations"]["treats"]:
        if src not in treats_data:
            treats_data[src] = set()
        treats_data[src].add(tgt)

    treats = InMemoryRelationalMorphism(
        "treats",
        bio_kg.types["Drug"],
        bio_kg.types["Disease"],
        relation_data=treats_data,
        cardinality=Cardinality.MANY_TO_MANY,
    )
    bio_kg.relations["treats"] = treats

    # participates_in: Protein → BiologicalProcess (many-to-many)
    participates_data = {}
    for src, tgt in data["relations"]["participates_in"]:
        if src not in participates_data:
            participates_data[src] = set()
        participates_data[src].add(tgt)

    participates_in = InMemoryRelationalMorphism(
        "participates_in",
        bio_kg.types["Protein"],
        bio_kg.types["BiologicalProcess"],
        relation_data=participates_data,
        cardinality=Cardinality.MANY_TO_MANY,
    )
    bio_kg.relations["participates_in"] = participates_in

    # targets: Drug → Protein (many-to-many)
    targets_data = {}
    for src, tgt in data["relations"]["targets"]:
        if src not in targets_data:
            targets_data[src] = set()
        targets_data[src].add(tgt)

    targets = InMemoryRelationalMorphism(
        "targets",
        bio_kg.types["Drug"],
        bio_kg.types["Protein"],
        relation_data=targets_data,
        cardinality=Cardinality.MANY_TO_MANY,
    )
    bio_kg.relations["targets"] = targets

    return bio_kg
